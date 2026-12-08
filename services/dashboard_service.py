"""
dashboard_service.py
----------------------
Calcula todos los números que se muestran en el dashboard, leyendo
directo de la base de datos. No guarda nada "cacheado": cada vez que
se abre o se refresca el dashboard, se vuelve a consultar todo, así
siempre se ve el estado real del negocio en ese momento.

Nota sobre el stock: como decidimos mantener LOTE (control de
vencimiento por partida), el stock de un producto NO es una columna
fija — es la suma de `cantidad_disponible` de todos sus lotes vivos.
"""

from database.connection import get_connection
from config import DIAS_PROXIMO_A_VENCER


def resumen_admin() -> dict:
    """Todos los números del dashboard de administrador, en un solo dict."""
    conn = get_connection()
    try:
        cursor = conn.cursor()

        cursor.execute(
            """
            SELECT COALESCE(SUM(total), 0) AS total
            FROM ventas
            WHERE date(fecha_hora) = date('now','localtime')
              AND estado != 'anulada'
            """
        )
        ventas_hoy = cursor.fetchone()["total"]

        cursor.execute(
            """
            SELECT COALESCE(SUM(monto), 0) AS total
            FROM gastos
            WHERE date(fecha_hora) = date('now','localtime')
            """
        )
        gastos_hoy = cursor.fetchone()["total"]

        cursor.execute("SELECT COUNT(*) AS total FROM productos WHERE estado = 'activo'")
        total_productos = cursor.fetchone()["total"]

        cursor.execute(
            """
            SELECT COUNT(*) AS total FROM productos p
            WHERE p.estado = 'activo'
              AND (
                    SELECT COALESCE(SUM(l.cantidad_disponible), 0)
                    FROM lotes l WHERE l.id_producto = p.id_producto
                  ) < p.stock_minimo
            """
        )
        stock_bajo = cursor.fetchone()["total"]

        cursor.execute(
            """
            SELECT COUNT(*) AS total FROM lotes
            WHERE cantidad_disponible > 0
              AND date(fecha_vencimiento) BETWEEN date('now','localtime')
                  AND date('now','localtime', ?)
            """,
            (f"+{DIAS_PROXIMO_A_VENCER} days",),
        )
        proximos_a_vencer = cursor.fetchone()["total"]

        cursor.execute(
            """
            SELECT metodo_pago, COALESCE(SUM(total), 0) AS total
            FROM ventas
            WHERE date(fecha_hora) = date('now','localtime')
              AND estado != 'anulada'
            GROUP BY metodo_pago
            """
        )
        ventas_por_metodo = {"efectivo": 0, "qr": 0, "tarjeta": 0}
        for fila in cursor.fetchall():
            if fila["metodo_pago"] in ventas_por_metodo:
                ventas_por_metodo[fila["metodo_pago"]] = fila["total"]

        return {
            "ventas_hoy": ventas_hoy,
            "gastos_hoy": gastos_hoy,
            "ganancia_estimada_hoy": ventas_hoy - gastos_hoy,
            "total_productos": total_productos,
            "stock_bajo": stock_bajo,
            "proximos_a_vencer": proximos_a_vencer,
            "ventas_efectivo": ventas_por_metodo["efectivo"],
            "ventas_qr": ventas_por_metodo["qr"],
            "ventas_tarjeta": ventas_por_metodo["tarjeta"],
        }
    finally:
        conn.close()


def mis_ventas_recientes(id_usuario: int, limite: int = 10) -> list:
    """Últimas ventas registradas por un empleado en particular."""
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT id_venta, fecha_hora, total, metodo_pago, estado
            FROM ventas
            WHERE id_usuario = ?
            ORDER BY fecha_hora DESC
            LIMIT ?
            """,
            (id_usuario, limite),
        )
        return [dict(fila) for fila in cursor.fetchall()]
    finally:
        conn.close()
