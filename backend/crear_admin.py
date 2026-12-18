from getpass import getpass

from werkzeug.security import generate_password_hash
from database import obtener_conexion


def crear_administrador():
    print("\nCREAR ADMINISTRADOR ICCP\n")

    usuario = input("Nombre de usuario: ").strip()

    if not usuario or len(usuario) > 100:
        print("El usuario debe tener entre 1 y 100 caracteres.")
        return

    password = getpass("Contraseña: ")
    confirmacion = getpass("Repetir contraseña: ")

    if password != confirmacion:
        print("Las contraseñas no coinciden.")
        return

    if len(password) < 12:
        print("La contraseña debe tener al menos 12 caracteres.")
        return

    if len(password) > 128:
        print("La contraseña es demasiado larga.")
        return

    password_hash = generate_password_hash(password)

    conexion = None
    cursor = None

    try:
        conexion = obtener_conexion()
        cursor = conexion.cursor()

        cursor.execute(
            """
            INSERT INTO usuarios_admin
                (usuario, password_hash, activo)
            VALUES (%s, %s, 1)
            """,
            (usuario, password_hash)
        )

        conexion.commit()

        print("\nAdministrador creado correctamente.")

    except Exception:
        if conexion is not None:
            conexion.rollback()

        print(
            "No fue posible crear el administrador. "
            "Comprueba la conexión y que el usuario no exista."
        )

    finally:
        if cursor is not None:
            cursor.close()

        if conexion is not None and conexion.is_connected():
            conexion.close()


if __name__ == "__main__":
    crear_administrador()
