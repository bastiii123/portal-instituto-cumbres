import re
from pathlib import Path

from flask import Flask, jsonify, request

from database import obtener_conexion


# Ubicación de la página institucional
BASE_DIR = Path(__file__).resolve().parent.parent
FRONTEND_DIR = BASE_DIR / "practica"


app = Flask(
    __name__,
    static_folder=str(FRONTEND_DIR),
    static_url_path=""
)


# Comprobar conexión entre Flask y MySQL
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


# Página principal del instituto
@app.get("/")
def inicio():
    return app.send_static_file("index.html")


# Registrar consultas del formulpario
@app.post("/api/contacto")
def registrar_contacto():
    datos = request.get_json(silent=True)

    if not isinstance(datos, dict):
        return jsonify({
            "ok": False,
            "mensaje": "Los datos enviados no son válidos."
        }), 400

    nombre = str(datos.get("nombre") or "").strip()
    email = str(datos.get("email") or "").strip()
    asunto = str(datos.get("asunto") or "").strip()
    mensaje = str(datos.get("mensaje") or "").strip()

    if not nombre or not email or not asunto or not mensaje:
        return jsonify({
            "ok": False,
            "mensaje": "Debes completar todos los campos."
        }), 400

    if len(nombre) > 150 or len(email) > 254 or len(asunto) > 200:
        return jsonify({
            "ok": False,
            "mensaje": "Uno de los campos supera el largo permitido."
        }), 400

    if len(mensaje) > 5000:
        return jsonify({
            "ok": False,
            "mensaje": "El mensaje no puede superar los 5000 caracteres."
        }), 400

    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        return jsonify({
            "ok": False,
            "mensaje": "Ingresa un correo electrónico válido."
        }), 400

    conexion = None
    cursor = None

    try:
        conexion = obtener_conexion()
        cursor = conexion.cursor()

        consulta = """
            INSERT INTO mensajes_contacto
                (nombre, email, asunto, mensaje)
            VALUES (%s, %s, %s, %s)
        """

        cursor.execute(
            consulta,
            (nombre, email, asunto, mensaje)
        )

        conexion.commit()

        return jsonify({
            "ok": True,
            "mensaje": "Tu consulta fue registrada correctamente."
        }), 201

    except Exception:
        if conexion is not None:
            conexion.rollback()

        app.logger.exception("Error al registrar contacto")

        return jsonify({
            "ok": False,
            "mensaje": "No fue posible registrar tu consulta."
        }), 500

    finally:
        if cursor is not None:
            cursor.close()

        if conexion is not None and conexion.is_connected():
            conexion.close()


# Iniciar Flask
# Esta parte siempre debe quedar al final del archivo
if __name__ == "__main__":
    app.run(debug=True)