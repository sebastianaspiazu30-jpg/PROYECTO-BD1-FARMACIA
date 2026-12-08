"""
inventario_service.py
------------------------
Maneja las ENTRADAS de mercadería (registro de nuevos lotes) y el
historial de movimientos de inventario.

Las salidas (ventas) se manejan desde ventas_service.py en la
Etapa 6, porque ahí es donde tiene sentido descontar stock de los
lotes (y elegir de cuál lote descontar, tipo PEPS: primero en
vencer, primero en salir).
"""

import re

from database.connection import get_connection
from utils.permisos import requiere_rol
from utils import sesion
from services.auditoria_service import registrar as registrar_auditoria
from utils.validaciones import (
    ValidacionError, validar_fecha_iso, validar_entero_positivo,
)


def _validar_fecha(fecha_texto: str) -> str:
    return validar_fecha_iso(fecha_texto, permitir_pasado=False, nombre_campo="fecha de vencimiento")


@requiere_rol("administrador")
def registrar_entrada(id_producto: int, cantidad, fecha_vencimiento: str,
                       numero_lote: str = "", id_compra=None) -> int:
    """
    Registra una entrada de mercadería: crea un lote nuevo y deja
    constancia en movimientos_inventario. El stock del producto sube
    automáticamente porque el stock se calcula en vivo desde los lotes.
    """
    try:
        cantidad = int(cantidad)
    except (TypeError, ValueError):
        raise ValidacionError("La cantidad debe ser un número entero.")
    if cantidad <= 0:
        raise ValidacionError("La cantidad debe ser mayor a cero.")

    fecha_vencimiento = _validar_fecha(fecha_vencimiento)

    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute("SELECT nombre FROM productos WHERE id_producto = ?", (id_producto,))
        producto = cur.fetchone()
        if not producto:
            raise ValidacionError("El producto seleccionado no existe.")

        cur.execute(
            """
            INSERT INTO lotes
                (id_producto, id_compra, numero_lote, cantidad_ingresada,
                 cantidad_disponible, fecha_vencimiento)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (id_producto, id_compra, (numero_lote or "").strip(),
             cantidad, cantidad, fecha_vencimiento),
        )
        id_lote = cur.lastrowid

        id_usuario = sesion.usuario_actual["id_usuario"]
        cur.execute(
            """
            INSERT INTO movimientos_inventario
                (id_producto, id_lote, tipo, cantidad, referencia, id_usuario)
            VALUES (?, ?, 'entrada', ?, ?, ?)
            """,
            (id_producto, id_lote, cantidad, f"lote:{id_lote}", id_usuario),
        )
        conn.commit()

        registrar_auditoria(
            id_usuario, "Registró entrada de stock", "inventario",
            f"+{cantidad} de '{producto['nombre']}' (lote {id_lote}, vence {fecha_vencimiento}).",
        )
        return id_lote
    finally:
        conn.close()


def listar_lotes_producto(id_producto: int) -> list:
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT * FROM lotes
            WHERE id_producto = ?
            ORDER BY fecha_vencimiento ASC
            """,
            (id_producto,),
        )
        return [dict(f) for f in cur.fetchall()]
    finally:
        conn.close()


def productos_proximos_a_vencer(dias: int) -> list:
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT p.id_producto, p.codigo, p.nombre, l.id_lote,
                   l.cantidad_disponible, l.fecha_vencimiento
            FROM lotes l
            JOIN productos p ON p.id_producto = l.id_producto
            WHERE l.cantidad_disponible > 0
              AND date(l.fecha_vencimiento) BETWEEN date('now','localtime')
                  AND date('now','localtime', ?)
            ORDER BY l.fecha_vencimiento ASC
            """,
            (f"+{dias} days",),
        )
        return [dict(f) for f in cur.fetchall()]
    finally:
        conn.close()


def productos_stock_bajo() -> list:
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT * FROM (
                SELECT p.id_producto, p.codigo, p.nombre, p.stock_minimo,
                       COALESCE((SELECT SUM(l.cantidad_disponible) FROM lotes l
                                 WHERE l.id_producto = p.id_producto), 0) AS stock_actual
                FROM productos p
                WHERE p.estado = 'activo'
            )
            WHERE stock_actual < stock_minimo
            ORDER BY nombre
            """
        )
        return [dict(f) for f in cur.fetchall()]
    finally:
        conn.close()


def historial_movimientos(id_producto=None, limite: int = 50) -> list:
    conn = get_connection()
    try:
        cur = conn.cursor()
        if id_producto:
            cur.execute(
                """
                SELECT m.*, p.nombre AS nombre_producto, u.nombre_completo AS nombre_usuario
                FROM movimientos_inventario m
                JOIN productos p ON p.id_producto = m.id_producto
                JOIN usuarios u ON u.id_usuario = m.id_usuario
                WHERE m.id_producto = ?
                ORDER BY m.fecha_hora DESC
                LIMIT ?
                """,
                (id_producto, limite),
            )
        else:
            cur.execute(
                """
                SELECT m.*, p.nombre AS nombre_producto, u.nombre_completo AS nombre_usuario
                FROM movimientos_inventario m
                JOIN productos p ON p.id_producto = m.id_producto
                JOIN usuarios u ON u.id_usuario = m.id_usuario
                ORDER BY m.fecha_hora DESC
                LIMIT ?
                """,
                (limite,),
            )
        return [dict(f) for f in cur.fetchall()]
    finally:
        conn.close()
