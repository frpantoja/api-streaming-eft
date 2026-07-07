from flask import Flask, request, jsonify, Response
import json
import os
import csv
import io
from datetime import datetime

app = Flask(__name__)

ARCHIVO_JSONL = "datos_streaming.jsonl"

@app.route("/", methods=["GET"])
def inicio():
    return jsonify({"estado": "API EFT Streaming activa"})

@app.route("/recibir-datos", methods=["POST"])
def recibir_datos():
    try:
        datos = request.get_json(force=True)
        if not datos:
            return jsonify({"error": "JSON inválido"}), 400

        registro = {
            "fecha_recepcion": datetime.now().isoformat(),
            "data": datos
        }

        with open(ARCHIVO_JSONL, "a", encoding="utf-8") as f:
            f.write(json.dumps(registro) + "\n")

        return jsonify({"estado": "OK", "mensaje": "Dato recibido"}), 200

    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/ver-datos", methods=["GET"])
def ver_datos():
    if not os.path.exists(ARCHIVO_JSONL):
        return jsonify([])
    registros = []
    with open(ARCHIVO_JSONL, "r", encoding="utf-8") as f:
        for linea in f:
            try:
                registros.append(json.loads(linea))
            except:
                continue
    return jsonify(registros)

@app.route("/datos-limpios", methods=["GET"])
def datos_limpios():
    if not os.path.exists(ARCHIVO_JSONL):
        return jsonify([])

    vistos = set()
    limpios = []

    with open(ARCHIVO_JSONL, "r", encoding="utf-8") as f:
        for linea in f:
            try:
                registro = json.loads(linea)
                fecha_recepcion = registro.get("fecha_recepcion", "")
                datos = registro.get("data", {})

                # Aplanar si viene como lista
                items = datos if isinstance(datos, list) else [datos]

                for item in items:
                    componente = str(item.get("componente", item.get("producto", ""))).strip()
                    precio = item.get("precio", item.get("price", None))
                    timestamp = str(item.get("timestamp", item.get("fecha", fecha_recepcion))).strip()

                    # Validación
                    observacion = ""
                    estado = "OK"
                    if not componente:
                        observacion = "Componente vacío"
                        estado = "OBSERVADO"
                    try:
                        precio = float(precio)
                        if precio <= 0:
                            observacion = "Precio inválido"
                            estado = "OBSERVADO"
                    except:
                        observacion = "Precio no numérico"
                        estado = "OBSERVADO"

                    # Control duplicidad
                    clave = f"{componente}_{precio}_{timestamp}"
                    if clave in vistos:
                        continue
                    vistos.add(clave)

                    limpios.append({
                        "fecha_recepcion": fecha_recepcion,
                        "componente": componente,
                        "precio": precio,
                        "timestamp": timestamp,
                        "estado_validacion": estado,
                        "observaciones": observacion
                    })
            except:
                continue

    return jsonify({"total": len(limpios), "datos": limpios})

@app.route("/descargar-csv", methods=["GET"])
def descargar_csv():
    if not os.path.exists(ARCHIVO_JSONL):
        return Response("fecha_recepcion,componente,precio,timestamp,estado_validacion,observaciones\n",
                        mimetype="text/csv")

    vistos = set()
    filas = []

    with open(ARCHIVO_JSONL, "r", encoding="utf-8") as f:
        for linea in f:
            try:
                registro = json.loads(linea)
                fecha_recepcion = registro.get("fecha_recepcion", "")
                datos = registro.get("data", {})
                items = datos if isinstance(datos, list) else [datos]

                for item in items:
                    componente = str(item.get("componente", item.get("producto", ""))).strip()
                    precio = item.get("precio", item.get("price", None))
                    timestamp = str(item.get("timestamp", item.get("fecha", fecha_recepcion))).strip()

                    observacion = ""
                    estado = "OK"
                    if not componente:
                        observacion = "Componente vacío"
                        estado = "OBSERVADO"
                    try:
                        precio = float(precio)
                        if precio <= 0:
                            observacion = "Precio inválido"
                            estado = "OBSERVADO"
                    except:
                        observacion = "Precio no numérico"
                        estado = "OBSERVADO"

                    clave = f"{componente}_{precio}_{timestamp}"
                    if clave in vistos:
                        continue
                    vistos.add(clave)

                    filas.append({
                        "fecha_recepcion": fecha_recepcion,
                        "componente": componente,
                        "precio": precio,
                        "timestamp": timestamp,
                        "estado_validacion": estado,
                        "observaciones": observacion
                    })
            except:
                continue

    output = io.StringIO()
    campos = ["fecha_recepcion", "componente", "precio", "timestamp", "estado_validacion", "observaciones"]
    writer = csv.DictWriter(output, fieldnames=campos)
    writer.writeheader()
    writer.writerows(filas)

    return Response(output.getvalue(), mimetype="text/csv",
                    headers={"Content-Disposition": "attachment; filename=streaming_limpios.csv"})

@app.route("/resumen", methods=["GET"])
def resumen():
    if not os.path.exists(ARCHIVO_JSONL):
        return jsonify({})

    componentes = {}
    total_registros = 0

    with open(ARCHIVO_JSONL, "r", encoding="utf-8") as f:
        for linea in f:
            try:
                registro = json.loads(linea)
                datos = registro.get("data", {})
                items = datos if isinstance(datos, list) else [datos]
                for item in items:
                    componente = str(item.get("componente", item.get("producto", "Sin nombre"))).strip()
                    precio = float(item.get("precio", item.get("price", 0)))
                    componentes[componente] = componentes.get(componente, 0) + 1
                    total_registros += 1
            except:
                continue

    return jsonify({
        "total_registros": total_registros,
        "componentes": componentes
    })

if __name__ == "__main__":
    app.run(debug=True)