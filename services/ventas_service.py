"""
ventas_service.py
--------------------
El corazón de la aplicación. Registra una venta completa:

1. Valida que haya stock suficiente de cada producto (sumando entre
   TODOS sus lotes vigentes, no vencidos).
2. Descuenta el stock usando PEPS (Primero en Expirar, Primero en
   Salir): se consume primero del lote que vence más pronto. Si ese
   lote no alcanza, se sigue con el siguiente, y así hasta completar
   la cantidad pedida — una misma línea del carrito puede terminar
   generando varias filas en detalle_ventas si tuvo que tomar de más
   de un lote.
3. Si el método de pago es 'fiado', exige un cliente y crea un
   registro en creditos_cliente con el saldo pendiente.
4. Todo ocurre en una sola transacción: si algo falla, no se
   descuenta stock de nada.
"""

from datetime import date

from database.connection import get_connection
from utils.permisos import requiere_rol
from utils import sesion
from services.auditoria_service import registrar as registrar_auditoria
from services import caja_service
from utils.validaciones import ValidacionError, validar_entero_positivo

METODOS_PAGO_VENTA = ["efectivo", "qr", "tarjeta", "fiado"]


def _validar_carrito(carrito):
    if not carrito:
        raise ValidacionError("El carrito está vacío. Agrega al menos un producto.")
    lineas = []
    for i, item in enumerate(carrito, start=1):
        try:
            id_producto = int(item["id_producto"])
        except (TypeError, ValueError, KeyError):
            raise ValidacionError(f"Línea {i}: producto inválido.")
        cantidad = validar_entero_positivo(item.get("cantidad"), f"cantidad (línea {i})")
        lineas.append({"id_producto": id_producto, "cantidad": cantidad})
    return lineas


@requiere_rol("administrador", "empleado")
def registrar_venta(carrito, metodo_pago: str, id_cliente=None) -> int:
    lineas = _validar_carrito(carrito)

    if metodo_pago not in METODOS_PAGO_VENTA:
        raise ValidacionError(f"Método de pago inválido: {metodo_pago}")

    if metodo_pago == "fiado" and not id_cliente:
        raise ValidacionError("Para una venta fiada debes seleccionar un cliente.")

    id_usuario = sesion.usuario_actual["id_usuario"]
    hoy = date.today().isoformat()

    conn = get_connection()
    try:
        cur = conn.cursor()

        if id_cliente:
            cur.execute("SELECT 1 FROM clientes WHERE id_cliente = ? AND estado='activo'",
                        (id_cliente,))
            if not cur.fetchone():
                raise ValidacionError("El cliente seleccionado no existe o está inactivo.")

        detalle_final = []  # [(id_producto, id_lote, cantidad, precio_unitario)]
        total = 0.0

        for linea in lineas:
            cur.execute(
                "SELECT nombre, precio_venta, estado FROM productos WHERE id_producto = ?",
                (linea["id_producto"],),
            )
            producto = cur.fetchone()
            if not producto or producto["estado"] != "activo":
                raise ValidacionError(f"El producto id={linea['id_producto']} no existe o no está activo.")

            precio_unitario = producto["precio_venta"]
            cantidad_restante = linea["cantidad"]

            # PEPS: lotes vigentes (no vencidos, con stock) ordenados por
            # fecha de vencimiento ascendente -> se consumen primero.
            cur.execute(
                """
                SELECT id_lote, cantidad_disponible FROM lotes
                WHERE id_producto = ? AND cantidad_disponible > 0
                  AND date(fecha_vencimiento) >= date(?)
                ORDER BY fecha_vencimiento ASC
                """,
                (linea["id_producto"], hoy),
            )
            lotes_disponibles = cur.fetchall()

            for lote in lotes_disponibles:
                if cantidad_restante <= 0:
                    break
                tomar = min(cantidad_restante, lote["cantidad_disponible"])
                detalle_final.append(
                    (linea["id_producto"], lote["id_lote"], tomar, precio_unitario)
                )
                cantidad_restante -= tomar

            if cantidad_restante > 0:
                stock_total = sum(l["cantidad_disponible"] for l in lotes_disponibles)
                raise ValidacionError(
                    f"Stock insuficiente de '{producto['nombre']}' "
                    f"(disponible: {stock_total}, solicitado: {linea['cantidad']})."
                )

            total += linea["cantidad"] * precio_unitario

        # Todo validado: recién ahora se escribe en la base de datos.
        estado_venta = "fiada" if metodo_pago == "fiado" else "pagada"
        cur.execute(
            """
            INSERT INTO ventas (id_cliente, id_usuario, metodo_pago, estado, total)
            VALUES (?, ?, ?, ?, ?)
            """,
            (id_cliente, id_usuario, metodo_pago, estado_venta, total),
        )
        id_venta = cur.lastrowid

        for id_producto, id_lote, cantidad, precio_unitario in detalle_final:
            cur.execute(
                """
                INSERT INTO detalle_ventas (id_venta, id_lote, cantidad, precio_unitario)
                VALUES (?, ?, ?, ?)
                """,
                (id_venta, id_lote, cantidad, precio_unitario),
            )
            cur.execute(
                "UPDATE lotes SET cantidad_disponible = cantidad_disponible - ? WHERE id_lote = ?",
                (cantidad, id_lote),
            )
            cur.execute(
                """
                INSERT INTO movimientos_inventario
                    (id_producto, id_lote, tipo, cantidad, referencia, id_usuario)
                VALUES (?, ?, 'salida', ?, ?, ?)
                """,
                (id_producto, id_lote, cantidad, f"venta:{id_venta}", id_usuario),
            )

        if metodo_pago == "fiado":
            cur.execute(
                """
                INSERT INTO creditos_cliente (id_cliente, id_venta, monto_total, saldo_pendiente, estado)
                VALUES (?, ?, ?, ?, 'pendiente')
                """,
                (id_cliente, id_venta, total, total),
            )
        else:
            # Venta pagada de inmediato: si hay una caja abierta, se
            # registra como ingreso en esa caja.
            caja_service.registrar_movimiento(
                cur, "ingreso_venta", total, metodo_pago, f"venta:{id_venta}"
            )

        conn.commit()

        registrar_auditoria(
            id_usuario, "Registró venta", "ventas",
            f"Venta #{id_venta}, total Bs {total:.2f}, pago: {metodo_pago}.",
        )
        return id_venta
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def listar_ventas(limite: int = 200, solo_usuario=None) -> list:
    conn = get_connection()
    try:
        cur = conn.cursor()
        condicion = "WHERE v.id_usuario = ?" if solo_usuario else ""
        parametros = [solo_usuario] if solo_usuario else []
        cur.execute(
            f"""
            SELECT v.*, u.nombre_completo AS nombre_usuario,
                   c.nombre AS nombre_cliente, c.apellido AS apellido_cliente
            FROM ventas v
            JOIN usuarios u ON u.id_usuario = v.id_usuario
            LEFT JOIN clientes c ON c.id_cliente = v.id_cliente
            {condicion}
            ORDER BY v.fecha_hora DESC
            LIMIT ?
            """,
            parametros + [limite],
        )
        return [dict(f) for f in cur.fetchall()]
    finally:
        conn.close()


def detalle_venta(id_venta) -> list:
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT dv.*, p.nombre AS nombre_producto, p.codigo, l.fecha_vencimiento
            FROM detalle_ventas dv
            JOIN lotes l ON l.id_lote = dv.id_lote
            JOIN productos p ON p.id_producto = l.id_producto
            WHERE dv.id_venta = ?
            """,
            (id_venta,),
        )
        return [dict(f) for f in cur.fetchall()]
    finally:
        conn.close()
