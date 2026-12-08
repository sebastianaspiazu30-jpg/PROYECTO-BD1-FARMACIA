"""
compras_service.py
---------------------
Registra una compra a un proveedor, con varios productos a la vez.
Por cada línea de la compra:
  1. Se guarda el detalle (detalle_compras).
  2. Se crea un LOTE nuevo para ese producto, con su propia fecha de
     vencimiento, ligado a esta compra.
  3. Se deja constancia en movimientos_inventario.

Todo ocurre en UNA sola conexión/transacción: si una línea falla la
validación, no se guarda nada de la compra (ni siquiera las líneas
anteriores que sí habían pasado la validación) — se valida TODO
primero, y recién después se escribe en la base de datos.
"""

from database.connection import get_connection
from utils.permisos import requiere_rol
from utils import sesion
from services.auditoria_service import registrar as registrar_auditoria
from utils.validaciones import (
    ValidacionError, validar_fecha_iso, validar_entero_positivo,
    validar_numero_no_negativo,
)


def _validar_lineas(lineas):
    if not lineas:
        raise ValidacionError("La compra debe tener al menos un producto.")

    lineas_validadas = []
    for i, linea in enumerate(lineas, start=1):
        try:
            id_producto = int(linea["id_producto"])
        except (TypeError, ValueError, KeyError):
            raise ValidacionError(f"Línea {i}: selecciona un producto válido.")

        cantidad = validar_entero_positivo(linea.get("cantidad"), f"cantidad (línea {i})")
        precio = validar_numero_no_negativo(
            linea.get("precio_compra_unitario"), f"precio de compra (línea {i})"
        )
        fecha_vencimiento = validar_fecha_iso(
            linea.get("fecha_vencimiento"), permitir_pasado=False,
            nombre_campo=f"fecha de vencimiento (línea {i})",
        )
        numero_lote = (linea.get("numero_lote") or "").strip()

        lineas_validadas.append({
            "id_producto": id_producto,
            "cantidad": cantidad,
            "precio_compra_unitario": precio,
            "fecha_vencimiento": fecha_vencimiento,
            "numero_lote": numero_lote,
        })
    return lineas_validadas


@requiere_rol("administrador")
def registrar_compra(id_proveedor, numero_factura, lineas) -> int:
    if not id_proveedor:
        raise ValidacionError("Selecciona un proveedor.")

    lineas = _validar_lineas(lineas)
    total = sum(l["cantidad"] * l["precio_compra_unitario"] for l in lineas)
    id_usuario = sesion.usuario_actual["id_usuario"]

    conn = get_connection()
    try:
        cur = conn.cursor()

        cur.execute("SELECT nombre, plazo_credito_dias FROM proveedores WHERE id_proveedor = ?",
                    (id_proveedor,))
        proveedor = cur.fetchone()
        if not proveedor:
            raise ValidacionError("El proveedor seleccionado no existe.")

        # Heurística simple: si el proveedor da plazo de crédito, la compra
        # queda "pendiente" de pago; si no, se asume pagada de contado.
        estado = "pendiente" if (proveedor["plazo_credito_dias"] or 0) > 0 else "pagada"

        cur.execute(
            """
            INSERT INTO compras (id_proveedor, id_usuario, numero_factura, total, estado)
            VALUES (?, ?, ?, ?, ?)
            """,
            (id_proveedor, id_usuario, (numero_factura or "").strip(), total, estado),
        )
        id_compra = cur.lastrowid

        for linea in lineas:
            cur.execute("SELECT nombre FROM productos WHERE id_producto = ?",
                        (linea["id_producto"],))
            producto = cur.fetchone()
            if not producto:
                raise ValidacionError(f"El producto id={linea['id_producto']} no existe.")

            cur.execute(
                """
                INSERT INTO detalle_compras
                    (id_compra, id_producto, cantidad, precio_compra_unitario)
                VALUES (?, ?, ?, ?)
                """,
                (id_compra, linea["id_producto"], linea["cantidad"],
                 linea["precio_compra_unitario"]),
            )

            cur.execute(
                """
                INSERT INTO lotes
                    (id_producto, id_compra, numero_lote, cantidad_ingresada,
                     cantidad_disponible, fecha_vencimiento)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (linea["id_producto"], id_compra, linea["numero_lote"],
                 linea["cantidad"], linea["cantidad"], linea["fecha_vencimiento"]),
            )
            id_lote = cur.lastrowid

            cur.execute(
                """
                INSERT INTO movimientos_inventario
                    (id_producto, id_lote, tipo, cantidad, referencia, id_usuario)
                VALUES (?, ?, 'entrada', ?, ?, ?)
                """,
                (linea["id_producto"], id_lote, linea["cantidad"],
                 f"compra:{id_compra}", id_usuario),
            )

        conn.commit()

        registrar_auditoria(
            id_usuario, "Registró compra", "compras",
            f"Compra #{id_compra} a '{proveedor['nombre']}', total Bs {total:.2f}, "
            f"{len(lineas)} producto(s).",
        )
        return id_compra
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def listar_compras(limite: int = 100) -> list:
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT c.*, p.nombre AS nombre_proveedor, u.nombre_completo AS nombre_usuario
            FROM compras c
            JOIN proveedores p ON p.id_proveedor = c.id_proveedor
            JOIN usuarios u ON u.id_usuario = c.id_usuario
            ORDER BY c.fecha DESC
            LIMIT ?
            """,
            (limite,),
        )
        return [dict(f) for f in cur.fetchall()]
    finally:
        conn.close()


def detalle_compra(id_compra) -> list:
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT dc.*, p.nombre AS nombre_producto, p.codigo
            FROM detalle_compras dc
            JOIN productos p ON p.id_producto = dc.id_producto
            WHERE dc.id_compra = ?
            """,
            (id_compra,),
        )
        return [dict(f) for f in cur.fetchall()]
    finally:
        conn.close()
