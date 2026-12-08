"""
gastos_service.py
--------------------
Registro de gastos operativos (alquiler, servicios, sueldos, etc.).
Si hay una caja abierta, cada gasto queda como un egreso en esa
caja — así al cerrar se puede ver cuánto salió por gastos, aparte
de las compras a proveedores.
"""

from database.connection import get_connection
from utils.permisos import requiere_rol
from utils import sesion
from services.auditoria_service import registrar as registrar_auditoria
from services import caja_service
from utils.validaciones import ValidacionError, validar_texto_no_vacio, validar_numero_no_negativo

CATEGORIAS_GASTO = [
    "Alquiler", "Electricidad", "Agua", "Internet", "Sueldos",
    "Transporte", "Limpieza", "Compra de materiales", "Otros",
]
METODOS_PAGO_GASTO = ["efectivo", "qr", "tarjeta"]


@requiere_rol("administrador")
def registrar_gasto(concepto, categoria, monto, metodo_pago, descripcion="") -> int:
    concepto = validar_texto_no_vacio(concepto, "concepto")
    monto = validar_numero_no_negativo(monto, "monto")
    if monto <= 0:
        raise ValidacionError("El monto del gasto debe ser mayor a cero.")
    if metodo_pago not in METODOS_PAGO_GASTO:
        raise ValidacionError(f"Método de pago inválido: {metodo_pago}")

    id_usuario = sesion.usuario_actual["id_usuario"]

    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            INSERT INTO gastos (concepto, categoria, monto, metodo_pago, id_usuario, descripcion)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (concepto, categoria or "Otros", monto, metodo_pago, id_usuario,
             (descripcion or "").strip()),
        )
        id_gasto = cur.lastrowid

        caja_service.registrar_movimiento(
            cur, "pago_gasto", monto, metodo_pago, f"gasto:{id_gasto}"
        )

        conn.commit()

        registrar_auditoria(
            id_usuario, "Registró gasto", "gastos",
            f"Gasto '{concepto}' ({categoria}) por Bs {monto:.2f}.",
        )
        return id_gasto
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def listar_gastos(limite: int = 200) -> list:
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT g.*, u.nombre_completo AS nombre_usuario
            FROM gastos g
            JOIN usuarios u ON u.id_usuario = g.id_usuario
            ORDER BY g.fecha_hora DESC
            LIMIT ?
            """,
            (limite,),
        )
        return [dict(f) for f in cur.fetchall()]
    finally:
        conn.close()
