"""
caja_service.py
------------------
Maneja la apertura y cierre de caja, y el resumen de movimientos.

Solo puede haber UNA caja abierta a la vez. Mientras la caja está
abierta, cada venta pagada (no fiada), cada pago de crédito, cada
gasto y cada retiro personal quedan registrados como un movimiento
de caja — así, al cerrar, se puede comparar el efectivo que
debería haber contra el que realmente hay ("registro de diferencias"
que pedía el prompt original).

Si NO hay caja abierta, las ventas y gastos igual funcionan (no se
bloquea el negocio), simplemente no quedan ligados a ninguna sesión
de caja.
"""

from database.connection import get_connection
from utils.permisos import requiere_rol
from utils import sesion
from services.auditoria_service import registrar as registrar_auditoria
from utils.validaciones import ValidacionError, validar_numero_no_negativo

TIPOS_INGRESO = ("ingreso_venta", "pago_credito")
TIPOS_EGRESO = ("pago_gasto", "retiro")


def id_caja_abierta(cur) -> int:
    """
    Devuelve el id de la caja abierta (o None), usando un cursor que
    ya pertenece a una transacción en curso. Se usa desde
    ventas_service y gastos_service para saber si deben o no generar
    un movimiento de caja, dentro de la MISMA transacción de la venta
    o el gasto (para que todo se guarde junto o nada se guarde).
    """
    cur.execute("SELECT id_caja FROM cajas WHERE fecha_cierre IS NULL LIMIT 1")
    fila = cur.fetchone()
    return fila["id_caja"] if fila else None


def registrar_movimiento(cur, tipo: str, monto: float, metodo_pago: str, referencia: str):
    """Inserta un movimiento de caja en la caja abierta, si existe."""
    id_caja = id_caja_abierta(cur)
    if id_caja is None:
        return None
    cur.execute(
        """
        INSERT INTO movimientos_caja (id_caja, tipo, monto, metodo_pago, referencia)
        VALUES (?, ?, ?, ?, ?)
        """,
        (id_caja, tipo, monto, metodo_pago, referencia),
    )
    return cur.lastrowid


@requiere_rol("administrador")
def abrir_caja(monto_apertura) -> int:
    monto_apertura = validar_numero_no_negativo(monto_apertura, "monto de apertura")

    conn = get_connection()
    try:
        cur = conn.cursor()
        if id_caja_abierta(cur) is not None:
            raise ValidacionError("Ya hay una caja abierta. Ciérrala antes de abrir otra.")

        id_usuario = sesion.usuario_actual["id_usuario"]
        cur.execute(
            "INSERT INTO cajas (id_usuario, monto_apertura) VALUES (?, ?)",
            (id_usuario, monto_apertura),
        )
        conn.commit()
        id_caja = cur.lastrowid

        registrar_auditoria(
            id_usuario, "Abrió caja", "caja",
            f"Caja #{id_caja} abierta con Bs {monto_apertura:.2f}.",
        )
        return id_caja
    finally:
        conn.close()


def obtener_caja_abierta() -> dict:
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT c.*, u.nombre_completo AS nombre_usuario
            FROM cajas c
            JOIN usuarios u ON u.id_usuario = c.id_usuario
            WHERE c.fecha_cierre IS NULL
            LIMIT 1
            """
        )
        fila = cur.fetchone()
        return dict(fila) if fila else None
    finally:
        conn.close()


def resumen_caja(id_caja) -> dict:
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute("SELECT * FROM cajas WHERE id_caja = ?", (id_caja,))
        caja = cur.fetchone()
        if not caja:
            raise ValidacionError("La caja indicada no existe.")

        cur.execute(
            """
            SELECT tipo, metodo_pago, COALESCE(SUM(monto), 0) AS total
            FROM movimientos_caja
            WHERE id_caja = ?
            GROUP BY tipo, metodo_pago
            """,
            (id_caja,),
        )
        filas = cur.fetchall()

        por_metodo = {"efectivo": 0.0, "qr": 0.0, "tarjeta": 0.0}
        total_ingresos = 0.0
        total_egresos = 0.0

        for f in filas:
            if f["tipo"] in TIPOS_INGRESO:
                total_ingresos += f["total"]
                if f["metodo_pago"] in por_metodo:
                    por_metodo[f["metodo_pago"]] += f["total"]
            elif f["tipo"] in TIPOS_EGRESO:
                total_egresos += f["total"]

        monto_esperado = caja["monto_apertura"] + total_ingresos - total_egresos

        return {
            "caja": dict(caja),
            "total_ingresos": total_ingresos,
            "total_egresos": total_egresos,
            "monto_esperado": monto_esperado,
            "efectivo": por_metodo["efectivo"],
            "qr": por_metodo["qr"],
            "tarjeta": por_metodo["tarjeta"],
        }
    finally:
        conn.close()


@requiere_rol("administrador")
def cerrar_caja(monto_cierre, observaciones: str = "") -> dict:
    monto_cierre = validar_numero_no_negativo(monto_cierre, "monto de cierre")

    conn = get_connection()
    try:
        cur = conn.cursor()
        id_caja = id_caja_abierta(cur)
        if id_caja is None:
            raise ValidacionError("No hay ninguna caja abierta para cerrar.")
    finally:
        conn.close()

    resumen = resumen_caja(id_caja)
    diferencia = monto_cierre - resumen["monto_esperado"]

    conn = get_connection()
    try:
        conn.execute(
            """
            UPDATE cajas
            SET fecha_cierre = datetime('now','localtime'),
                monto_cierre = ?, diferencia = ?, observaciones = ?
            WHERE id_caja = ?
            """,
            (monto_cierre, diferencia, (observaciones or "").strip(), id_caja),
        )
        conn.commit()
    finally:
        conn.close()

    id_usuario = sesion.usuario_actual["id_usuario"]
    registrar_auditoria(
        id_usuario, "Cerró caja", "caja",
        f"Caja #{id_caja} cerrada. Esperado: Bs {resumen['monto_esperado']:.2f}, "
        f"contado: Bs {monto_cierre:.2f}, diferencia: Bs {diferencia:.2f}.",
    )
    return {"id_caja": id_caja, "diferencia": diferencia, **resumen}


@requiere_rol("administrador")
def registrar_retiro(monto, observaciones: str = ""):
    monto = validar_numero_no_negativo(monto, "monto del retiro")
    if monto <= 0:
        raise ValidacionError("El monto del retiro debe ser mayor a cero.")

    conn = get_connection()
    try:
        cur = conn.cursor()
        id_caja = id_caja_abierta(cur)
        if id_caja is None:
            raise ValidacionError("No hay ninguna caja abierta. Abre una caja primero.")

        registrar_movimiento(cur, "retiro", monto, None, (observaciones or "retiro manual"))
        conn.commit()

        registrar_auditoria(
            sesion.usuario_actual["id_usuario"], "Registró retiro de caja", "caja",
            f"Retiro de Bs {monto:.2f}. {observaciones or ''}".strip(),
        )
    finally:
        conn.close()


def listar_historial_cajas(limite: int = 30) -> list:
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT c.*, u.nombre_completo AS nombre_usuario
            FROM cajas c
            JOIN usuarios u ON u.id_usuario = c.id_usuario
            ORDER BY c.fecha_apertura DESC
            LIMIT ?
            """,
            (limite,),
        )
        return [dict(f) for f in cur.fetchall()]
    finally:
        conn.close()
