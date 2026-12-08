"""
auditoria_service.py
---------------------
Registra en la tabla `auditoria` quién hizo qué y cuándo. Se usa
desde otros services (login, ventas, productos, etc.) para dejar
rastro de las operaciones importantes.
"""

from database.connection import get_connection


def registrar(id_usuario: int, accion: str, modulo: str, descripcion: str = ""):
    conn = get_connection()
    try:
        conn.execute(
            """
            INSERT INTO auditoria (id_usuario, accion, modulo, descripcion)
            VALUES (?, ?, ?, ?)
            """,
            (id_usuario, accion, modulo, descripcion),
        )
        conn.commit()
    finally:
        conn.close()


def listar_auditoria(limite: int = 300, id_usuario=None, modulo=None) -> list:
    conn = get_connection()
    try:
        cur = conn.cursor()
        condiciones = []
        parametros = []
        if id_usuario:
            condiciones.append("a.id_usuario = ?")
            parametros.append(id_usuario)
        if modulo:
            condiciones.append("a.modulo = ?")
            parametros.append(modulo)
        where = f"WHERE {' AND '.join(condiciones)}" if condiciones else ""
        cur.execute(
            f"""
            SELECT a.*, u.nombre_completo AS nombre_usuario
            FROM auditoria a
            JOIN usuarios u ON u.id_usuario = a.id_usuario
            {where}
            ORDER BY a.fecha_hora DESC
            LIMIT ?
            """,
            parametros + [limite],
        )
        return [dict(f) for f in cur.fetchall()]
    finally:
        conn.close()
