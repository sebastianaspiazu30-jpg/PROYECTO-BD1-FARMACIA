"""
reportes_service.py
----------------------
Cada función devuelve (columnas, filas) listo para mostrarse en una
tabla o exportarse. columnas es una lista de nombres; filas es una
lista de tuplas con los valores en ese mismo orden.
"""

from database.connection import get_connection
from config import DIAS_PROXIMO_A_VENCER


def reporte_ventas(fecha_inicio, fecha_fin):
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT v.id_venta, v.fecha_hora,
                   COALESCE(c.nombre || ' ' || COALESCE(c.apellido,''), 'Sin cliente') AS cliente,
                   u.nombre_completo AS vendedor, v.metodo_pago, v.estado, v.total
            FROM ventas v
            JOIN usuarios u ON u.id_usuario = v.id_usuario
            LEFT JOIN clientes c ON c.id_cliente = v.id_cliente
            WHERE date(v.fecha_hora) BETWEEN date(?) AND date(?)
            ORDER BY v.fecha_hora DESC
            """,
            (fecha_inicio, fecha_fin),
        )
        columnas = ["#", "Fecha", "Cliente", "Vendedor", "Método", "Estado", "Total"]
        filas = [tuple(f) for f in cur.fetchall()]
        return columnas, filas
    finally:
        conn.close()


def reporte_gastos(fecha_inicio, fecha_fin):
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT g.fecha_hora, g.concepto, g.categoria, g.monto, g.metodo_pago,
                   u.nombre_completo AS registrado_por
            FROM gastos g
            JOIN usuarios u ON u.id_usuario = g.id_usuario
            WHERE date(g.fecha_hora) BETWEEN date(?) AND date(?)
            ORDER BY g.fecha_hora DESC
            """,
            (fecha_inicio, fecha_fin),
        )
        columnas = ["Fecha", "Concepto", "Categoría", "Monto", "Método", "Registrado por"]
        filas = [tuple(f) for f in cur.fetchall()]
        return columnas, filas
    finally:
        conn.close()


def reporte_compras(fecha_inicio, fecha_fin):
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT c.fecha, p.nombre AS proveedor, c.numero_factura, c.total, c.estado,
                   u.nombre_completo AS registrado_por
            FROM compras c
            JOIN proveedores p ON p.id_proveedor = c.id_proveedor
            JOIN usuarios u ON u.id_usuario = c.id_usuario
            WHERE date(c.fecha) BETWEEN date(?) AND date(?)
            ORDER BY c.fecha DESC
            """,
            (fecha_inicio, fecha_fin),
        )
        columnas = ["Fecha", "Proveedor", "Factura", "Total", "Estado", "Registrado por"]
        filas = [tuple(f) for f in cur.fetchall()]
        return columnas, filas
    finally:
        conn.close()


def reporte_ganancias(fecha_inicio, fecha_fin):
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT COALESCE(SUM(total), 0) FROM ventas
            WHERE date(fecha_hora) BETWEEN date(?) AND date(?) AND estado != 'anulada'
            """,
            (fecha_inicio, fecha_fin),
        )
        total_ventas = cur.fetchone()[0]

        cur.execute(
            """
            SELECT COALESCE(SUM(monto), 0) FROM gastos
            WHERE date(fecha_hora) BETWEEN date(?) AND date(?)
            """,
            (fecha_inicio, fecha_fin),
        )
        total_gastos = cur.fetchone()[0]

        columnas = ["Concepto", "Monto"]
        filas = [
            ("Total ventas", total_ventas),
            ("Total gastos", total_gastos),
            ("Ganancia estimada", total_ventas - total_gastos),
        ]
        return columnas, filas
    finally:
        conn.close()


def reporte_ventas_por_empleado(fecha_inicio, fecha_fin):
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT u.nombre_completo, COUNT(*) AS cantidad_ventas, COALESCE(SUM(v.total), 0) AS total
            FROM ventas v
            JOIN usuarios u ON u.id_usuario = v.id_usuario
            WHERE date(v.fecha_hora) BETWEEN date(?) AND date(?) AND v.estado != 'anulada'
            GROUP BY u.id_usuario
            ORDER BY total DESC
            """,
            (fecha_inicio, fecha_fin),
        )
        columnas = ["Empleado", "Cantidad de ventas", "Total vendido"]
        filas = [tuple(f) for f in cur.fetchall()]
        return columnas, filas
    finally:
        conn.close()


def reporte_ventas_por_metodo_pago(fecha_inicio, fecha_fin):
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT metodo_pago, COUNT(*) AS cantidad, COALESCE(SUM(total), 0) AS total
            FROM ventas
            WHERE date(fecha_hora) BETWEEN date(?) AND date(?) AND estado != 'anulada'
            GROUP BY metodo_pago
            ORDER BY total DESC
            """,
            (fecha_inicio, fecha_fin),
        )
        columnas = ["Método de pago", "Cantidad de ventas", "Total"]
        filas = [tuple(f) for f in cur.fetchall()]
        return columnas, filas
    finally:
        conn.close()


def reporte_productos_mas_vendidos(fecha_inicio, fecha_fin, limite=20):
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT p.codigo, p.nombre, SUM(dv.cantidad) AS unidades_vendidas,
                   SUM(dv.cantidad * dv.precio_unitario) AS total_vendido
            FROM detalle_ventas dv
            JOIN lotes l ON l.id_lote = dv.id_lote
            JOIN productos p ON p.id_producto = l.id_producto
            JOIN ventas v ON v.id_venta = dv.id_venta
            WHERE date(v.fecha_hora) BETWEEN date(?) AND date(?) AND v.estado != 'anulada'
            GROUP BY p.id_producto
            ORDER BY unidades_vendidas DESC
            LIMIT ?
            """,
            (fecha_inicio, fecha_fin, limite),
        )
        columnas = ["Código", "Producto", "Unidades vendidas", "Total vendido"]
        filas = [tuple(f) for f in cur.fetchall()]
        return columnas, filas
    finally:
        conn.close()


def reporte_inventario_actual():
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT p.codigo, p.nombre, c.nombre AS categoria,
                   COALESCE((SELECT SUM(l.cantidad_disponible) FROM lotes l
                             WHERE l.id_producto = p.id_producto), 0) AS stock_actual,
                   p.stock_minimo,
                   (SELECT MIN(l.fecha_vencimiento) FROM lotes l
                     WHERE l.id_producto = p.id_producto AND l.cantidad_disponible > 0) AS proximo_vencimiento
            FROM productos p
            LEFT JOIN categorias c ON c.id_categoria = p.id_categoria
            WHERE p.estado = 'activo'
            ORDER BY p.nombre
            """
        )
        columnas = ["Código", "Producto", "Categoría", "Stock actual", "Stock mínimo", "Próx. vencimiento"]
        filas = [tuple(f) for f in cur.fetchall()]
        return columnas, filas
    finally:
        conn.close()


def reporte_stock_bajo():
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT * FROM (
                SELECT p.codigo, p.nombre,
                       COALESCE((SELECT SUM(l.cantidad_disponible) FROM lotes l
                                 WHERE l.id_producto = p.id_producto), 0) AS stock_actual,
                       p.stock_minimo
                FROM productos p WHERE p.estado = 'activo'
            )
            WHERE stock_actual < stock_minimo
            ORDER BY nombre
            """
        )
        columnas = ["Código", "Producto", "Stock actual", "Stock mínimo"]
        filas = [tuple(f) for f in cur.fetchall()]
        return columnas, filas
    finally:
        conn.close()


def reporte_proximos_a_vencer(dias=None):
    dias = dias if dias is not None else DIAS_PROXIMO_A_VENCER
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT p.codigo, p.nombre, l.numero_lote, l.cantidad_disponible, l.fecha_vencimiento
            FROM lotes l
            JOIN productos p ON p.id_producto = l.id_producto
            WHERE l.cantidad_disponible > 0
              AND date(l.fecha_vencimiento) BETWEEN date('now','localtime')
                  AND date('now','localtime', ?)
            ORDER BY l.fecha_vencimiento ASC
            """,
            (f"+{dias} days",),
        )
        columnas = ["Código", "Producto", "Lote", "Cantidad", "Vence"]
        filas = [tuple(f) for f in cur.fetchall()]
        return columnas, filas
    finally:
        conn.close()


REPORTES_DISPONIBLES = {
    "Ventas": {"funcion": reporte_ventas, "usa_fecha": True},
    "Gastos": {"funcion": reporte_gastos, "usa_fecha": True},
    "Compras": {"funcion": reporte_compras, "usa_fecha": True},
    "Ganancias": {"funcion": reporte_ganancias, "usa_fecha": True},
    "Ventas por empleado": {"funcion": reporte_ventas_por_empleado, "usa_fecha": True},
    "Ventas por método de pago": {"funcion": reporte_ventas_por_metodo_pago, "usa_fecha": True},
    "Productos más vendidos": {"funcion": reporte_productos_mas_vendidos, "usa_fecha": True},
    "Inventario actual": {"funcion": reporte_inventario_actual, "usa_fecha": False},
    "Productos con poco stock": {"funcion": reporte_stock_bajo, "usa_fecha": False},
    "Productos próximos a vencer": {"funcion": reporte_proximos_a_vencer, "usa_fecha": False},
}
