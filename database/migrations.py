"""
migrations.py
--------------
Se encarga de "poner en marcha" la base de datos:
1. Crea todas las tablas (si no existen ya) leyendo schema.sql.
2. Inserta los roles base: administrador y empleado.
3. Crea un usuario administrador inicial, SOLO si todavía no existe
   ningún usuario en la tabla (así puedes correr este script varias
   veces sin que te duplique ni te resetee el admin).

Se puede ejecutar de dos formas:

    python -m database.migrations

o simplemente se llama a run_migrations() desde main.py al arrancar
la aplicación, para que la base de datos siempre esté lista.
"""

import os
import sys

# Permite ejecutar este archivo directamente (python database/migrations.py)
# además de como módulo (python -m database.migrations)
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database.connection import get_connection
from utils.seguridad import hash_password
from config import ROL_ADMINISTRADOR, ROL_EMPLEADO

SCHEMA_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "schema.sql")

# Credenciales del administrador inicial.
# IMPORTANTE: esto es solo para el primer arranque. En una etapa
# posterior agregaremos una pantalla para que el admin cambie su
# propia contraseña.
ADMIN_USUARIO_INICIAL = "admin"
ADMIN_PASSWORD_INICIAL = "admin123"


def crear_tablas(conn):
    with open(SCHEMA_PATH, "r", encoding="utf-8") as f:
        script_sql = f.read()
    conn.executescript(script_sql)
    conn.commit()
    print("[migrations] Tablas verificadas/creadas correctamente.")


def sembrar_roles(conn):
    cursor = conn.cursor()
    for rol in (ROL_ADMINISTRADOR, ROL_EMPLEADO):
        cursor.execute(
            "INSERT OR IGNORE INTO roles (nombre) VALUES (?)", (rol,)
        )
    conn.commit()
    print("[migrations] Roles base verificados (administrador, empleado).")


def crear_admin_inicial(conn):
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) AS total FROM usuarios")
    total_usuarios = cursor.fetchone()["total"]

    if total_usuarios > 0:
        print("[migrations] Ya existen usuarios, no se crea admin de nuevo.")
        return

    cursor.execute(
        "SELECT id_rol FROM roles WHERE nombre = ?", (ROL_ADMINISTRADOR,)
    )
    id_rol_admin = cursor.fetchone()["id_rol"]

    password_hash, salt = hash_password(ADMIN_PASSWORD_INICIAL)

    cursor.execute(
        """
        INSERT INTO usuarios
            (nombre_usuario, password_hash, password_salt,
             nombre_completo, id_rol, activo)
        VALUES (?, ?, ?, ?, ?, 1)
        """,
        (
            ADMIN_USUARIO_INICIAL,
            password_hash,
            salt,
            "Administrador",
            id_rol_admin,
        ),
    )
    conn.commit()
    print(
        f"[migrations] Usuario administrador creado -> "
        f"usuario: '{ADMIN_USUARIO_INICIAL}' / contraseña: '{ADMIN_PASSWORD_INICIAL}'"
    )
    print("[migrations] IMPORTANTE: cambia esta contraseña en cuanto puedas iniciar sesión.")


def run_migrations():
    conn = get_connection()
    try:
        crear_tablas(conn)
        sembrar_roles(conn)
        crear_admin_inicial(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    run_migrations()
