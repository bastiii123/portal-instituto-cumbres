from flask import Flask, jsonify

from database import obtener_conexion

from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent.parent
FRONTEND_DIR = BASE_DIR / "practica"

app = Flask(
    __name__,
    static_folder=str(FRONTEND_DIR),
    static_url_path=""
)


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

@app.get("/")
def inicio():
    return app.send_static_file("index.html")

if __name__ == "__main__":
    app.run(debug=True)