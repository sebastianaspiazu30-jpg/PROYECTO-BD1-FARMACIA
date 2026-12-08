"""
connection.py
--------------
Punto único para abrir conexiones a la base de datos SQLite.

¿Por qué centralizar esto en una sola función en vez de que cada
archivo haga su propio sqlite3.connect(...)?
1. Si mañana cambiamos la ruta de la BD, o agregamos configuración
   extra (timeouts, modo WAL, etc.), lo hacemos en un solo lugar.
2. Nos aseguramos de que TODAS las conexiones activen las llaves
   foráneas (SQLite las trae desactivadas por defecto) y devuelvan
   filas tipo diccionario (sqlite3.Row) en vez de tuplas planas,
   para que el resto del código pueda hacer fila["nombre"] en vez
   de fila[3].
"""

import sqlite3
from config import DB_PATH


def get_connection():
    """
    Abre y devuelve una conexión nueva a la base de datos.

    Se usa así en el resto del proyecto:

        from database.connection import get_connection
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM productos")
        ...
        conn.close()
    """
    conn = sqlite3.connect(DB_PATH)

    # Sin esto, SQLite ignora las restricciones FOREIGN KEY
    # (por ejemplo, dejaría insertar una venta con un id_cliente
    # que no existe). Lo activamos siempre.
    conn.execute("PRAGMA foreign_keys = ON;")

    # Permite acceder a las columnas por nombre: fila["nombre"]
    conn.row_factory = sqlite3.Row

    return conn
