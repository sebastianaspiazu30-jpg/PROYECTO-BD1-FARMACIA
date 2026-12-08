"""
auth_service.py
----------------
Lógica de autenticación, separada de la interfaz gráfica.

¿Por qué separarla en un "service" en vez de escribirla directo en
la pantalla de login? Porque así, si mañana agregamos una API, o
pruebas automáticas, o cambiamos de Tkinter a otra librería, esta
lógica no se toca: la pantalla solo LLAMA a estas funciones.
"""

from database.connection import get_connection
from utils.seguridad import verify_password


class LoginError(Exception):
    """Error esperado al fallar un login (usuario/contraseña incorrectos,
    o cuenta desactivada). Se distingue de un error inesperado de BD."""
    pass


def autenticar(nombre_usuario: str, password: str) -> dict:
    """
    Verifica las credenciales contra la base de datos.

    Devuelve un diccionario con los datos del usuario (incluyendo el
    nombre del rol) si todo es correcto.

    Lanza LoginError con un mensaje claro si:
    - el usuario no existe
    - la contraseña es incorrecta
    - el usuario está desactivado
    """
    if not nombre_usuario or not password:
        raise LoginError("Debes ingresar usuario y contraseña.")

    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT u.id_usuario, u.nombre_usuario, u.nombre_completo,
                   u.password_hash, u.password_salt, u.activo,
                   r.nombre AS nombre_rol
            FROM usuarios u
            JOIN roles r ON r.id_rol = u.id_rol
            WHERE u.nombre_usuario = ? COLLATE NOCASE
            """,
            (nombre_usuario,),
        )
        fila = cursor.fetchone()

        if fila is None:
            raise LoginError("Usuario o contraseña incorrectos.")

        if fila["activo"] != 1:
            raise LoginError("Este usuario está desactivado. Contacta al administrador.")

        if not verify_password(password, fila["password_hash"], fila["password_salt"]):
            raise LoginError("Usuario o contraseña incorrectos.")

        return dict(fila)
    finally:
        conn.close()
