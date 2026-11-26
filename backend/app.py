from flask import Flask, jsonify

from database import obtener_conexion


app = Flask(__name__)


@app.get("/api/health")
def verificar_sistema():
    conexion = None
    cursor = None

    try:
        conexion = obtener_conexion()
        cursor = conexion.cursor()
        cursor.execute("SELECT DATABASE(), NOW()")
        base_datos, fecha_servidor = cursor.fetchone()

        return jsonify({
            "ok": True,
            "mensaje": "Flask está conectado correctamente con MySQL",
            "base_datos": base_datos,
            "fecha_servidor": fecha_servidor.isoformat()
        }), 200

    except Exception:
        return jsonify({
            "ok": False,
            "mensaje": "No fue posible conectar con la base de datos"
        }), 500

    finally:
        if cursor is not None:
            cursor.close()

        if conexion is not None and conexion.is_connected():
            conexion.close()


if __name__ == "__main__":
    app.run(debug=True)