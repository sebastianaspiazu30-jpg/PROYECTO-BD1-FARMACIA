"""
clientes_service.py
----------------------
CRUD de clientes, más el manejo de créditos (fiado): consultar
deudas pendientes y registrar pagos parciales o totales.
"""

from database.connection import get_connection
from utils.permisos import requiere_rol
from utils import sesion
from services.auditoria_service import registrar as registrar_auditoria
from services import caja_service
from utils.validaciones import ValidacionError, validar_texto_no_vacio, validar_numero_no_negativo


def crear_cliente(nombre, apellido, telefono, direccion, ci_nit) -> int:
    nombre = validar_texto_no_vacio(nombre, "nombre")

    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            INSERT INTO clientes (nombre, apellido, telefono, direccion, ci_nit, estado)
            VALUES (?, ?, ?, ?, ?, 'activo')
            """,
            (nombre, (apellido or "").strip(), (telefono or "").strip(),
             (direccion or "").strip(), (ci_nit or "").strip()),
        )
        conn.commit()
        return cur.lastrowid
    finally:
        conn.close()


@requiere_rol("administrador")
def editar_cliente(id_cliente, nombre, apellido, telefono, direccion, ci_nit):
    nombre = validar_texto_no_vacio(nombre, "nombre")
    conn = get_connection()
    try:
        conn.execute(
            """
            UPDATE clientes SET nombre=?, apellido=?, telefono=?, direccion=?, ci_nit=?
            WHERE id_cliente=?
            """,
            (nombre, (apellido or "").strip(), (telefono or "").strip(),
             (direccion or "").strip(), (ci_nit or "").strip(), id_cliente),
        )
        conn.commit()
    finally:
        conn.close()


@requiere_rol("administrador")
def desactivar_cliente(id_cliente):
    conn = get_connection()
    try:
        conn.execute("UPDATE clientes SET estado='inactivo' WHERE id_cliente=?", (id_cliente,))
        conn.commit()
    finally:
        conn.close()


def listar_clientes(busqueda: str = "", solo_activos: bool = True) -> list:
    conn = get_connection()
    try:
        cur = conn.cursor()
        condiciones = []
        parametros = []
        if solo_activos:
            condiciones.append("estado = 'activo'")
        if busqueda:
            condiciones.append("(nombre LIKE ? OR apellido LIKE ? OR ci_nit LIKE ?)")
            comodin = f"%{busqueda}%"
            parametros.extend([comodin, comodin, comodin])
        where = f"WHERE {' AND '.join(condiciones)}" if condiciones else ""
        cur.execute(
            f"""
            SELECT c.*,
                   COALESCE((SELECT SUM(cr.saldo_pendiente) FROM creditos_cliente cr
                             WHERE cr.id_cliente = c.id_cliente
                               AND cr.estado != 'pagado_total'), 0) AS deuda_total
            FROM clientes c
            {where}
            ORDER BY c.nombre
            """,
            parametros,
        )
        return [dict(f) for f in cur.fetchall()]
    finally:
        conn.close()


def listar_creditos_pendientes(id_cliente=None) -> list:
    conn = get_connection()
    try:
        cur = conn.cursor()
        if id_cliente:
            cur.execute(
                """
                SELECT cr.*, c.nombre, c.apellido
                FROM creditos_cliente cr
                JOIN clientes c ON c.id_cliente = cr.id_cliente
                WHERE cr.id_cliente = ? AND cr.estado != 'pagado_total'
                ORDER BY cr.fecha ASC
                """,
                (id_cliente,),
            )
        else:
            cur.execute(
                """
                SELECT cr.*, c.nombre, c.apellido
                FROM creditos_cliente cr
                JOIN clientes c ON c.id_cliente = cr.id_cliente
                WHERE cr.estado != 'pagado_total'
                ORDER BY cr.fecha ASC
                """
            )
        return [dict(f) for f in cur.fetchall()]
    finally:
        conn.close()


def registrar_pago_credito(id_credito, monto):
    monto = validar_numero_no_negativo(monto, "monto del pago")
    if monto <= 0:
        raise ValidacionError("El monto del pago debe ser mayor a cero.")

    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute("SELECT * FROM creditos_cliente WHERE id_credito = ?", (id_credito,))
        credito = cur.fetchone()
        if not credito:
            raise ValidacionError("El crédito indicado no existe.")
        if monto > credito["saldo_pendiente"]:
            raise ValidacionError(
                f"El pago (Bs {monto:.2f}) es mayor al saldo pendiente "
                f"(Bs {credito['saldo_pendiente']:.2f})."
            )

        id_usuario = sesion.usuario_actual["id_usuario"]
        cur.execute(
            "INSERT INTO pagos_credito (id_credito, id_usuario, monto) VALUES (?, ?, ?)",
            (id_credito, id_usuario, monto),
        )

        nuevo_saldo = credito["saldo_pendiente"] - monto
        nuevo_estado = "pagado_total" if nuevo_saldo <= 0 else "pagado_parcial"
        cur.execute(
            "UPDATE creditos_cliente SET saldo_pendiente=?, estado=? WHERE id_credito=?",
            (nuevo_saldo, nuevo_estado, id_credito),
        )

        caja_service.registrar_movimiento(
            cur, "pago_credito", monto, "efectivo", f"credito:{id_credito}"
        )

        conn.commit()

        registrar_auditoria(
            id_usuario, "Registró pago de crédito", "clientes",
            f"Pago de Bs {monto:.2f} al crédito #{id_credito}. Saldo restante: Bs {nuevo_saldo:.2f}.",
        )
    finally:
        conn.close()
