"""
usuarios_service.py
----------------------
CRUD de usuarios del sistema (administradores y empleados). Solo el
administrador puede crear, editar, desactivar, o resetear la
contraseña de otro usuario.
"""

import sqlite3

from database.connection import get_connection
from utils.permisos import requiere_rol
from utils import sesion
from utils.seguridad import hash_password
from services.auditoria_service import registrar as registrar_auditoria
from utils.validaciones import ValidacionError, validar_texto_no_vacio

LARGO_MINIMO_PASSWORD = 4


def _validar_password(password):
    if not password or len(password) < LARGO_MINIMO_PASSWORD:
        raise ValidacionError(f"La contraseña debe tener al menos {LARGO_MINIMO_PASSWORD} caracteres.")
    if password != password.strip():
        raise ValidacionError("La contraseña no puede empezar ni terminar con espacios.")


@requiere_rol("administrador")
def crear_usuario(nombre_usuario, password, nombre_completo, nombre_rol) -> int:
    nombre_usuario = validar_texto_no_vacio(nombre_usuario, "usuario")
    nombre_completo = validar_texto_no_vacio(nombre_completo, "nombre completo")
    if any(c.isspace() for c in nombre_usuario):
        raise ValidacionError("El nombre de usuario no puede tener espacios.")
    _validar_password(password)

    conn = get_connection()
    try:
        cur = conn.cursor()
        # sin distinguir mayúsculas: "Maria" y "maria" serían confusos en el login
        cur.execute("SELECT 1 FROM usuarios WHERE nombre_usuario = ? COLLATE NOCASE", (nombre_usuario,))
        if cur.fetchone():
            raise ValidacionError(f"Ya existe un usuario con el nombre '{nombre_usuario}'.")

        cur.execute("SELECT id_rol FROM roles WHERE nombre = ?", (nombre_rol,))
        fila_rol = cur.fetchone()
        if not fila_rol:
            raise ValidacionError(f"Rol inválido: {nombre_rol}")

        password_hash, salt = hash_password(password)
        try:
            cur.execute(
                """
                INSERT INTO usuarios (nombre_usuario, password_hash, password_salt,
                                        nombre_completo, id_rol, activo)
                VALUES (?, ?, ?, ?, ?, 1)
                """,
                (nombre_usuario, password_hash, salt, nombre_completo, fila_rol["id_rol"]),
            )
            conn.commit()
        except sqlite3.IntegrityError:
            raise ValidacionError(f"Ya existe un usuario con el nombre '{nombre_usuario}'.")
        except sqlite3.OperationalError as error:
            if "locked" in str(error):
                raise ValidacionError(
                    "La base de datos está ocupada (¿abierta en DB Browser con cambios sin guardar?). "
                    "Cierra ese programa e intenta de nuevo."
                )
            raise
        id_usuario = cur.lastrowid

        registrar_auditoria(
            sesion.usuario_actual["id_usuario"], "Creó usuario", "usuarios",
            f"Usuario '{nombre_usuario}' ({nombre_rol}) creado.",
        )
        return id_usuario
    finally:
        conn.close()


@requiere_rol("administrador")
def cambiar_password(id_usuario, nueva_password):
    _validar_password(nueva_password)

    password_hash, salt = hash_password(nueva_password)
    conn = get_connection()
    try:
        conn.execute(
            "UPDATE usuarios SET password_hash=?, password_salt=? WHERE id_usuario=?",
            (password_hash, salt, id_usuario),
        )
        conn.commit()
        registrar_auditoria(
            sesion.usuario_actual["id_usuario"], "Cambió contraseña", "usuarios",
            f"Contraseña actualizada para usuario id={id_usuario}.",
        )
    finally:
        conn.close()


@requiere_rol("administrador")
def cambiar_estado_activo(id_usuario, activo: bool):
    if sesion.usuario_actual["id_usuario"] == id_usuario and not activo:
        raise ValidacionError("No puedes desactivar tu propio usuario.")

    conn = get_connection()
    try:
        conn.execute(
            "UPDATE usuarios SET activo=? WHERE id_usuario=?", (1 if activo else 0, id_usuario)
        )
        conn.commit()
        accion = "Activó usuario" if activo else "Desactivó usuario"
        registrar_auditoria(
            sesion.usuario_actual["id_usuario"], accion, "usuarios", f"Usuario id={id_usuario}."
        )
    finally:
        conn.close()


def listar_usuarios() -> list:
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT u.id_usuario, u.nombre_usuario, u.nombre_completo, u.activo,
                   u.fecha_creacion, r.nombre AS nombre_rol
            FROM usuarios u
            JOIN roles r ON r.id_rol = u.id_rol
            ORDER BY u.nombre_completo
            """
        )
        return [dict(f) for f in cur.fetchall()]
    finally:
        conn.close()
