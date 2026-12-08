"""
proveedores_service.py
-------------------------
CRUD de proveedores. Mismo patrón que productos_service.py: solo el
administrador puede crear/editar/desactivar, pero cualquiera con
sesión puede consultar la lista (aunque en la práctica solo el
administrador tiene el botón "Proveedores" en su menú).
"""

from database.connection import get_connection
from utils.permisos import requiere_rol
from utils import sesion
from services.auditoria_service import registrar as registrar_auditoria
from utils.validaciones import ValidacionError, validar_texto_no_vacio


@requiere_rol("administrador")
def crear_proveedor(nombre, empresa, telefono, correo, direccion, nit,
                     plazo_credito_dias) -> int:
    nombre = validar_texto_no_vacio(nombre, "nombre")
    try:
        plazo_credito_dias = int(plazo_credito_dias) if plazo_credito_dias else 0
    except (TypeError, ValueError):
        raise ValidacionError("El plazo de crédito debe ser un número entero de días.")
    if plazo_credito_dias < 0:
        raise ValidacionError("El plazo de crédito no puede ser negativo.")

    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            INSERT INTO proveedores
                (nombre, empresa, telefono, correo, direccion, nit, plazo_credito_dias, estado)
            VALUES (?, ?, ?, ?, ?, ?, ?, 'activo')
            """,
            (nombre, (empresa or "").strip(), (telefono or "").strip(),
             (correo or "").strip(), (direccion or "").strip(),
             (nit or "").strip(), plazo_credito_dias),
        )
        conn.commit()
        id_proveedor = cur.lastrowid
        registrar_auditoria(
            sesion.usuario_actual["id_usuario"], "Creó proveedor", "proveedores",
            f"Proveedor '{nombre}' creado.",
        )
        return id_proveedor
    finally:
        conn.close()


@requiere_rol("administrador")
def editar_proveedor(id_proveedor, nombre, empresa, telefono, correo, direccion,
                      nit, plazo_credito_dias):
    nombre = validar_texto_no_vacio(nombre, "nombre")
    try:
        plazo_credito_dias = int(plazo_credito_dias) if plazo_credito_dias else 0
    except (TypeError, ValueError):
        raise ValidacionError("El plazo de crédito debe ser un número entero de días.")

    conn = get_connection()
    try:
        conn.execute(
            """
            UPDATE proveedores
            SET nombre=?, empresa=?, telefono=?, correo=?, direccion=?, nit=?, plazo_credito_dias=?
            WHERE id_proveedor=?
            """,
            (nombre, (empresa or "").strip(), (telefono or "").strip(),
             (correo or "").strip(), (direccion or "").strip(),
             (nit or "").strip(), plazo_credito_dias, id_proveedor),
        )
        conn.commit()
        registrar_auditoria(
            sesion.usuario_actual["id_usuario"], "Editó proveedor", "proveedores",
            f"Proveedor id={id_proveedor} actualizado.",
        )
    finally:
        conn.close()


@requiere_rol("administrador")
def desactivar_proveedor(id_proveedor):
    conn = get_connection()
    try:
        conn.execute(
            "UPDATE proveedores SET estado='inactivo' WHERE id_proveedor=?", (id_proveedor,)
        )
        conn.commit()
        registrar_auditoria(
            sesion.usuario_actual["id_usuario"], "Desactivó proveedor", "proveedores",
            f"Proveedor id={id_proveedor} desactivado.",
        )
    finally:
        conn.close()


def listar_proveedores(busqueda: str = "", solo_activos: bool = True) -> list:
    conn = get_connection()
    try:
        cur = conn.cursor()
        condiciones = []
        parametros = []
        if solo_activos:
            condiciones.append("estado = 'activo'")
        if busqueda:
            condiciones.append("(nombre LIKE ? OR empresa LIKE ?)")
            comodin = f"%{busqueda}%"
            parametros.extend([comodin, comodin])
        where = f"WHERE {' AND '.join(condiciones)}" if condiciones else ""
        cur.execute(f"SELECT * FROM proveedores {where} ORDER BY nombre", parametros)
        return [dict(f) for f in cur.fetchall()]
    finally:
        conn.close()


def obtener_proveedor(id_proveedor) -> dict:
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute("SELECT * FROM proveedores WHERE id_proveedor = ?", (id_proveedor,))
        fila = cur.fetchone()
        return dict(fila) if fila else None
    finally:
        conn.close()
