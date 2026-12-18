import os
import re
import secrets
from functools import wraps
from pathlib import Path

from dotenv import load_dotenv
from flask import (
    Flask, jsonify, request, render_template, redirect,
    url_for, session, flash, abort
)
from werkzeug.security import check_password_hash
from database import obtener_conexion

# Ubicación de la página institucional
BASE_DIR = Path(__file__).resolve().parent.parent
FRONTEND_DIR = BASE_DIR / "practica"

app = Flask(__name__, static_folder=str(FRONTEND_DIR), static_url_path="")

# Configuración de sesiones administrativas
load_dotenv(Path(__file__).resolve().parent / ".env")
app.config["SECRET_KEY"] = os.getenv("SECRET_KEY")
if not app.config["SECRET_KEY"]:
    raise RuntimeError("Falta SECRET_KEY en backend/.env")
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
app.config["SESSION_COOKIE_SECURE"] = (
    os.getenv("COOKIE_SECURE", "false").lower() == "true"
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


# Registrar consultas del formulario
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
            INSERT INTO mensajes_contacto (nombre, email, asunto, mensaje)
            VALUES (%s, %s, %s, %s)
        """
        cursor.execute(consulta, (nombre, email, asunto, mensaje))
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


# Obtener noticias publicadas
@app.get("/api/noticias")
def obtener_noticias():
    conexion = None
    cursor = None
    try:
        conexion = obtener_conexion()
        cursor = conexion.cursor(dictionary=True)
        consulta = """
            SELECT n.id, n.titulo, n.resumen, n.contenido,
                   n.imagen_url, n.fecha_publicacion,
                   c.nombre AS categoria
            FROM noticias n
            INNER JOIN categorias c ON n.categoria_id = c.id
            WHERE n.publicada = 1
            ORDER BY n.fecha_publicacion DESC, n.id DESC
            LIMIT 20
        """
        cursor.execute(consulta)
        noticias = cursor.fetchall()
        for noticia in noticias:
            fecha = noticia["fecha_publicacion"]
            noticia["fecha_publicacion"] = fecha.isoformat() if fecha else None
        return jsonify({"ok": True, "noticias": noticias}), 200
    except Exception:
        app.logger.exception("Error al obtener noticias")
        return jsonify({
            "ok": False,
            "mensaje": "No fue posible cargar las noticias."
        }), 500
    finally:
        if cursor is not None:
            cursor.close()
        if conexion is not None and conexion.is_connected():
            conexion.close()


# Autenticación administrativa ICCP
def administrador_requerido(funcion):
    @wraps(funcion)
    def protegida(*args, **kwargs):
        if not session.get("admin_id"):
            return redirect(url_for("login_admin"))
        return funcion(*args, **kwargs)
    return protegida


def obtener_token_csrf():
    if "csrf_token" not in session:
        session["csrf_token"] = secrets.token_hex(32)
    return session["csrf_token"]


def validar_csrf():
    token_enviado = request.form.get("csrf_token", "")
    token_sesion = session.get("csrf_token", "")
    if not token_sesion or not secrets.compare_digest(token_enviado, token_sesion):
        abort(400)


@app.context_processor
def agregar_csrf():
    return {"csrf_token": obtener_token_csrf}


@app.route("/admin/login", methods=["GET", "POST"])
def login_admin():
    if session.get("admin_id"):
        return redirect(url_for("panel_admin"))
    if request.method == "POST":
        validar_csrf()
        usuario = request.form.get("usuario", "").strip()
        password = request.form.get("password", "")
        if not usuario or not password:
            flash("Completa todos los campos.")
            return redirect(url_for("login_admin"))
        conexion = None
        cursor = None
        try:
            conexion = obtener_conexion()
            cursor = conexion.cursor(dictionary=True)
            cursor.execute("""
                SELECT id, usuario, password_hash, activo
                FROM usuarios_admin WHERE usuario = %s LIMIT 1
            """, (usuario,))
            administrador = cursor.fetchone()
            if (
                administrador and administrador["activo"]
                and check_password_hash(administrador["password_hash"], password)
            ):
                session.clear()
                session["admin_id"] = administrador["id"]
                session["admin_usuario"] = administrador["usuario"]
                return redirect(url_for("panel_admin"))
            flash("Usuario o contraseña incorrectos.")
        except Exception:
            app.logger.exception("Error en login administrativo")
            flash("No fue posible iniciar sesión.")
        finally:
            if cursor is not None:
                cursor.close()
            if conexion is not None and conexion.is_connected():
                conexion.close()
        return redirect(url_for("login_admin"))
    return render_template("login.html")


@app.get("/admin")
@administrador_requerido
def panel_admin():
    conexion = None
    cursor = None
    noticias = []
    categorias = []
    mensajes_contacto = []  # NUEVO: consultas recibidas
    try:
        conexion = obtener_conexion()
        cursor = conexion.cursor(dictionary=True)
        cursor.execute("""
            SELECT n.id, n.titulo, n.resumen, n.publicada,
                   n.fecha_publicacion, c.nombre AS categoria
            FROM noticias n
            INNER JOIN categorias c ON n.categoria_id = c.id
            ORDER BY n.creado_en DESC, n.id DESC
            LIMIT 100
        """)
        noticias = cursor.fetchall()
        cursor.execute("""
            SELECT id, nombre FROM categorias ORDER BY nombre
        """)
        categorias = cursor.fetchall()

        # NUEVO: recuperar las últimas 100 consultas, sin modificarlas
        cursor.execute("""
            SELECT id, nombre, email, asunto, mensaje,
                   fecha_recepcion, revisado
            FROM mensajes_contacto
            ORDER BY fecha_recepcion DESC, id DESC
            LIMIT 100
        """)
        mensajes_contacto = cursor.fetchall()
    except Exception:
        app.logger.exception("Error al cargar administración")
        flash("No fue posible cargar los datos administrativos.")
    finally:
        if cursor is not None:
            cursor.close()
        if conexion is not None and conexion.is_connected():
            conexion.close()
    return render_template(
        "admin.html",
        noticias=noticias,
        categorias=categorias,
        mensajes_contacto=mensajes_contacto  # NUEVO: entregar al HTML
    )


@app.post("/admin/logout")
@administrador_requerido
def logout_admin():
    validar_csrf()
    session.clear()
    return redirect(url_for("login_admin"))


# Crear noticias desde administración
@app.post("/admin/noticias/crear")
@administrador_requerido
def crear_noticia():
    validar_csrf()
    titulo = request.form.get("titulo", "").strip()
    resumen = request.form.get("resumen", "").strip()
    contenido = request.form.get("contenido", "").strip()
    imagen_url = request.form.get("imagen_url", "").strip()
    categoria_texto = request.form.get("categoria_id", "")
    accion = request.form.get("accion", "borrador")
    if not titulo or not contenido:
        flash("Debes completar el título y el contenido.")
        return redirect(url_for("panel_admin"))
    if (len(titulo) > 200 or len(resumen) > 500
            or len(imagen_url) > 500 or len(contenido) > 20000):
        flash("Uno de los campos supera el largo permitido.")
        return redirect(url_for("panel_admin"))
    if not categoria_texto.isdigit():
        flash("Selecciona una categoría válida.")
        return redirect(url_for("panel_admin"))
    if accion not in ("borrador", "publicar"):
        flash("Acción no válida.")
        return redirect(url_for("panel_admin"))
    categoria_id = int(categoria_texto)
    publicada = accion == "publicar"
    if imagen_url and not (
        imagen_url.startswith("https://") or imagen_url.startswith("/imagenes/")
    ):
        flash("La imagen debe utilizar una dirección HTTPS o una ruta local válida.")
        return redirect(url_for("panel_admin"))
    conexion = None
    cursor = None
    try:
        conexion = obtener_conexion()
        cursor = conexion.cursor()
        cursor.execute("SELECT id FROM categorias WHERE id = %s", (categoria_id,))
        if cursor.fetchone() is None:
            flash("La categoría seleccionada no existe.")
            return redirect(url_for("panel_admin"))
        consulta = """
            INSERT INTO noticias
                (categoria_id, titulo, resumen, contenido,
                 imagen_url, publicada, fecha_publicacion)
            VALUES (%s, %s, %s, %s, %s, %s,
                    CASE WHEN %s = 1 THEN NOW() ELSE NULL END)
        """
        cursor.execute(consulta, (
            categoria_id, titulo, resumen or None, contenido,
            imagen_url or None, publicada, publicada
        ))
        conexion.commit()
        if publicada:
            flash("Noticia publicada correctamente.")
        else:
            flash("Noticia guardada como borrador.")
    except Exception:
        if conexion is not None:
            conexion.rollback()
        app.logger.exception("Error al crear noticia")
        flash("No fue posible guardar la noticia.")
    finally:
        if cursor is not None:
            cursor.close()
        if conexion is not None and conexion.is_connected():
            conexion.close()
    return redirect(url_for("panel_admin"))


# Publicar y ocultar noticias existentes
@app.post("/admin/noticias/<int:noticia_id>/estado")
@administrador_requerido
def cambiar_estado_noticia(noticia_id):
    validar_csrf()
    accion = request.form.get("accion", "").strip()
    if accion not in ("publicar", "ocultar"):
        flash("La acción solicitada no es válida.")
        return redirect(url_for("panel_admin"))
    conexion = None
    cursor = None
    try:
        conexion = obtener_conexion()
        cursor = conexion.cursor()
        cursor.execute("SELECT publicada FROM noticias WHERE id = %s", (noticia_id,))
        noticia = cursor.fetchone()
        if noticia is None:
            flash("La noticia no existe.")
            return redirect(url_for("panel_admin"))
        publicada = accion == "publicar"
        if publicada:
            cursor.execute("""
                UPDATE noticias SET publicada = 1,
                    fecha_publicacion = CASE
                        WHEN fecha_publicacion IS NULL THEN NOW()
                        ELSE fecha_publicacion END
                WHERE id = %s
            """, (noticia_id,))
        else:
            cursor.execute("UPDATE noticias SET publicada = 0 WHERE id = %s", (noticia_id,))
        conexion.commit()
        if publicada:
            flash("Noticia publicada correctamente.")
        else:
            flash("La noticia fue ocultada correctamente.")
    except Exception:
        if conexion is not None:
            conexion.rollback()
        app.logger.exception("Error al cambiar estado de noticia")
        flash("No fue posible actualizar la noticia.")
    finally:
        if cursor is not None:
            cursor.close()
        if conexion is not None and conexion.is_connected():
            conexion.close()
    return redirect(url_for("panel_admin"))


# Eliminar noticias
@app.post("/admin/noticias/<int:noticia_id>/eliminar")
@administrador_requerido
def eliminar_noticia(noticia_id):
    validar_csrf()
    confirmacion = request.form.get("confirmacion", "")
    if confirmacion != "ELIMINAR":
        flash("No se confirmó la eliminación.")
        return redirect(url_for("panel_admin"))
    conexion = None
    cursor = None
    try:
        conexion = obtener_conexion()
        cursor = conexion.cursor()
        cursor.execute("DELETE FROM noticias WHERE id = %s", (noticia_id,))
        eliminadas = cursor.rowcount
        conexion.commit()
        if eliminadas == 1:
            flash("Noticia eliminada correctamente.")
        else:
            flash("No se encontró la noticia.")
    except Exception:
        if conexion is not None:
            conexion.rollback()
        app.logger.exception("Error al eliminar noticia")
        flash("No fue posible eliminar la noticia.")
    finally:
        if cursor is not None:
            cursor.close()
        if conexion is not None and conexion.is_connected():
            conexion.close()
    return redirect(url_for("panel_admin"))


# Editar noticias existentes
@app.route("/admin/noticias/<int:noticia_id>/editar", methods=["GET", "POST"])
@administrador_requerido
def editar_noticia(noticia_id):
    conexion = None
    cursor = None
    try:
        conexion = obtener_conexion()
        cursor = conexion.cursor(dictionary=True)
        cursor.execute("""
            SELECT id, categoria_id, titulo, resumen, contenido,
                   imagen_url, publicada
            FROM noticias WHERE id = %s
        """, (noticia_id,))
        noticia = cursor.fetchone()
        if noticia is None:
            flash("La noticia no existe.")
            return redirect(url_for("panel_admin"))
        if request.method == "POST":
            validar_csrf()
            titulo = request.form.get("titulo", "").strip()
            resumen = request.form.get("resumen", "").strip()
            contenido = request.form.get("contenido", "").strip()
            imagen_url = request.form.get("imagen_url", "").strip()
            categoria_texto = request.form.get("categoria_id", "")
            if not titulo or not contenido:
                flash("El título y el contenido son obligatorios.")
                return redirect(request.path)
            if (len(titulo) > 200 or len(resumen) > 500
                    or len(imagen_url) > 500 or len(contenido) > 20000):
                flash("Uno de los campos supera el largo permitido.")
                return redirect(request.path)
            if not categoria_texto.isdigit():
                flash("Selecciona una categoría válida.")
                return redirect(request.path)
            categoria_id = int(categoria_texto)
            if categoria_id < 1:
                flash("Selecciona una categoría válida.")
                return redirect(request.path)
            if imagen_url and not (
                imagen_url.startswith("https://") or imagen_url.startswith("/imagenes/")
            ):
                flash("La dirección de la imagen no es válida.")
                return redirect(request.path)
            cursor.execute("SELECT id FROM categorias WHERE id = %s", (categoria_id,))
            if cursor.fetchone() is None:
                flash("La categoría seleccionada no existe.")
                return redirect(request.path)
            cursor.execute("""
                UPDATE noticias SET categoria_id = %s, titulo = %s,
                    resumen = %s, contenido = %s, imagen_url = %s
                WHERE id = %s
            """, (
                categoria_id, titulo, resumen or None, contenido,
                imagen_url or None, noticia_id
            ))
            conexion.commit()
            flash("Noticia actualizada correctamente.")
            return redirect(url_for("panel_admin"))
        cursor.execute("SELECT id, nombre FROM categorias ORDER BY nombre")
        categorias = cursor.fetchall()
        return render_template(
            "editar_noticia.html", noticia=noticia, categorias=categorias
        )
    except Exception:
        if conexion is not None:
            conexion.rollback()
        app.logger.exception("Error al editar noticia")
        flash("No fue posible procesar la noticia.")
        return redirect(url_for("panel_admin"))
    finally:
        if cursor is not None:
            cursor.close()
        if conexion is not None and conexion.is_connected():
            conexion.close()


# NUEVO: marcar una consulta como revisada o pendiente
@app.post("/admin/consultas/<int:consulta_id>/estado")
@administrador_requerido
def cambiar_estado_consulta(consulta_id):
    validar_csrf()
    accion = request.form.get("accion", "").strip()
    if accion not in ("revisado", "pendiente"):
        flash("La acción solicitada no es válida.")
        return redirect(url_for("panel_admin") + "#consultas")

    conexion = None
    cursor = None
    try:
        conexion = obtener_conexion()
        cursor = conexion.cursor()
        nuevo_estado = accion == "revisado"
        cursor.execute("""
            UPDATE mensajes_contacto SET revisado = %s WHERE id = %s
        """, (nuevo_estado, consulta_id))
        # Una fila sin cambios también puede dar rowcount=0;
        # distinguirla de un ID inexistente.
        if cursor.rowcount == 0:
            cursor.execute("SELECT id FROM mensajes_contacto WHERE id = %s", (consulta_id,))
            existe = cursor.fetchone() is not None
            if existe:
                flash("La consulta ya tenía ese estado.")
            else:
                flash("No se encontró la consulta.")
        else:
            conexion.commit()
            if nuevo_estado:
                flash("Consulta marcada como revisada.")
            else:
                flash("Consulta marcada como pendiente.")
    except Exception:
        if conexion is not None:
            conexion.rollback()
        app.logger.exception("Error al actualizar el estado de una consulta")
        flash("No fue posible actualizar la consulta.")
    finally:
        if cursor is not None:
            cursor.close()
        if conexion is not None and conexion.is_connected():
            conexion.close()
    return redirect(url_for("panel_admin") + "#consultas")


# Iniciar Flask: mantener al final
if __name__ == "__main__":
    app.run(debug=True)
