from flask import Flask, request, jsonify, Response
import json
import csv
import io
from datetime import datetime

app = Flask(__name__)

# Almacenamiento en memoria
datos_recibidos = []

@app.route("/", methods=["GET"])
def inicio():
    return jsonify({"estado": "API EFT Streaming activa", "registros": len(datos_recibidos)})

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
        datos_recibidos.append(registro)
        print(f"POST RECIBIDO — total registros: {len(datos_recibidos)}")
        return jsonify({"estado": "OK", "total": len(datos_recibidos)}), 200

    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/ver-datos", methods=["GET"])
def ver_datos():
    return jsonify({"total": len(datos_recibidos), "datos": datos_recibidos})

@app.route("/datos-limpios", methods=["GET"])
def datos_limpios():
    vistos = set()
    limpios = []

    for registro in datos_recibidos:
        fecha_recepcion = registro.get("fecha_recepcion", "")
        datos = registro.get("data", {})
        items = datos if isinstance(datos, list) else [datos]

        for item in items:
            componente = str(item.get("componente", item.get("producto", item.get("nombre", "")))).strip()
            precio = item.get("precio", item.get("price", item.get("valor", None)))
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

            limpios.append({
                "fecha_recepcion": fecha_recepcion,
                "componente": componente,
                "precio": precio,
                "timestamp": timestamp,
                "estado_validacion": estado,
                "observaciones": observacion
            })

    return jsonify({"total": len(limpios), "datos": limpios})

@app.route("/descargar-csv", methods=["GET"])
def descargar_csv():
    vistos = set()
    filas = []

    for registro in datos_recibidos:
        fecha_recepcion = registro.get("fecha_recepcion", "")
        datos = registro.get("data", {})
        items = datos if isinstance(datos, list) else [datos]

        for item in items:
            componente = str(item.get("componente", item.get("producto", item.get("nombre", "")))).strip()
            precio = item.get("precio", item.get("price", item.get("valor", None)))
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

    output = io.StringIO()
    campos = ["fecha_recepcion", "componente", "precio", "timestamp", "estado_validacion", "observaciones"]
    writer = csv.DictWriter(output, fieldnames=campos)
    writer.writeheader()
    writer.writerows(filas)

    return Response(output.getvalue(), mimetype="text/csv",
                    headers={"Content-Disposition": "attachment; filename=streaming_limpios.csv"})

@app.route("/resumen", methods=["GET"])
def resumen():
    componentes = {}
    precios = {}

    for registro in datos_recibidos:
        datos = registro.get("data", {})
        items = datos if isinstance(datos, list) else [datos]
        for item in items:
            componente = str(item.get("componente", item.get("producto", item.get("nombre", "Sin nombre")))).strip()
            try:
                precio = float(item.get("precio", item.get("price", item.get("valor", 0))))
            except:
                precio = 0
            componentes[componente] = componentes.get(componente, 0) + 1
            if componente not in precios:
                precios[componente] = []
            precios[componente].append(precio)

    resumen_componentes = {
        c: {
            "total_registros": componentes[c],
            "precio_promedio": round(sum(precios[c]) / len(precios[c]), 2),
            "precio_max": max(precios[c]),
            "precio_min": min(precios[c])
        }
        for c in componentes
    }

    return jsonify({
        "total_registros": len(datos_recibidos),
        "componentes": resumen_componentes
    })

if __name__ == "__main__":
    app.run(debug=True)