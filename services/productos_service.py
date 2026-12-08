"""
productos_service.py
----------------------
Lógica de negocio para productos y categorías. Nada de esto sabe que
existe una interfaz gráfica: solo recibe datos, valida, y habla con
la base de datos. La ventana (ui/productos_page.py) solo llama a
estas funciones.

Sobre el stock: NO existe una columna "stock_actual" en productos.
El stock real es la suma de `cantidad_disponible` de todos los lotes
vivos de ese producto (ver inventario_service.py). Aquí, cuando
listamos productos, calculamos ese total al vuelo con una subconsulta.
"""

from database.connection import get_connection
from utils.permisos import requiere_rol
from utils import sesion
from services.auditoria_service import registrar as registrar_auditoria
from utils.validaciones import ValidacionError


# ---------------- Categorías ----------------

def listar_categorias() -> list:
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute("SELECT * FROM categorias ORDER BY nombre")
        return [dict(f) for f in cur.fetchall()]
    finally:
        conn.close()


@requiere_rol("administrador")
def crear_categoria(nombre: str) -> int:
    nombre = (nombre or "").strip()
    if not nombre:
        raise ValidacionError("El nombre de la categoría no puede estar vacío.")

    conn = get_connection()
    try:
        cur = conn.cursor()
        try:
            cur.execute("INSERT INTO categorias (nombre) VALUES (?)", (nombre,))
        except Exception:
            raise ValidacionError(f"Ya existe una categoría llamada '{nombre}'.")
        conn.commit()
        return cur.lastrowid
    finally:
        conn.close()


# ---------------- Productos ----------------

def _validar_datos_producto(codigo, nombre, precio_compra, precio_venta, stock_minimo):
    if not codigo or not codigo.strip():
        raise ValidacionError("El código del producto es obligatorio.")
    if not nombre or not nombre.strip():
        raise ValidacionError("El nombre del producto es obligatorio.")
    try:
        precio_compra = float(precio_compra)
        precio_venta = float(precio_venta)
    except (TypeError, ValueError):
        raise ValidacionError("Los precios deben ser números.")
    if precio_compra < 0 or precio_venta < 0:
        raise ValidacionError("Los precios no pueden ser negativos.")
    try:
        stock_minimo = int(stock_minimo)
    except (TypeError, ValueError):
        raise ValidacionError("El stock mínimo debe ser un número entero.")
    if stock_minimo < 0:
        raise ValidacionError("El stock mínimo no puede ser negativo.")
    return precio_compra, precio_venta, stock_minimo


@requiere_rol("administrador")
def crear_producto(codigo, nombre, id_categoria, descripcion, marca,
                    precio_compra, precio_venta, stock_minimo) -> int:
    precio_compra, precio_venta, stock_minimo = _validar_datos_producto(
        codigo, nombre, precio_compra, precio_venta, stock_minimo
    )

    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute("SELECT 1 FROM productos WHERE codigo = ?", (codigo.strip(),))
        if cur.fetchone():
            raise ValidacionError(f"Ya existe un producto con el código '{codigo}'.")

        cur.execute(
            """
            INSERT INTO productos
                (codigo, nombre, id_categoria, descripcion, marca,
                 precio_compra, precio_venta, stock_minimo, estado)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'activo')
            """,
            (codigo.strip(), nombre.strip(), id_categoria or None,
             (descripcion or "").strip(), (marca or "").strip(),
             precio_compra, precio_venta, stock_minimo),
        )
        conn.commit()
        id_producto = cur.lastrowid

        registrar_auditoria(
            sesion.usuario_actual["id_usuario"], "Creó producto", "productos",
            f"Producto '{nombre}' (código {codigo}) creado.",
        )
        return id_producto
    finally:
        conn.close()


@requiere_rol("administrador")
def editar_producto(id_producto, codigo, nombre, id_categoria, descripcion, marca,
                     precio_compra, precio_venta, stock_minimo):
    precio_compra, precio_venta, stock_minimo = _validar_datos_producto(
        codigo, nombre, precio_compra, precio_venta, stock_minimo
    )

    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            "SELECT 1 FROM productos WHERE codigo = ? AND id_producto != ?",
            (codigo.strip(), id_producto),
        )
        if cur.fetchone():
            raise ValidacionError(f"Ya existe otro producto con el código '{codigo}'.")

        cur.execute(
            """
            UPDATE productos
            SET codigo=?, nombre=?, id_categoria=?, descripcion=?, marca=?,
                precio_compra=?, precio_venta=?, stock_minimo=?
            WHERE id_producto=?
            """,
            (codigo.strip(), nombre.strip(), id_categoria or None,
             (descripcion or "").strip(), (marca or "").strip(),
             precio_compra, precio_venta, stock_minimo, id_producto),
        )
        conn.commit()

        registrar_auditoria(
            sesion.usuario_actual["id_usuario"], "Editó producto", "productos",
            f"Producto id={id_producto} actualizado.",
        )
    finally:
        conn.close()


@requiere_rol("administrador")
def desactivar_producto(id_producto):
    conn = get_connection()
    try:
        conn.execute(
            "UPDATE productos SET estado='inactivo' WHERE id_producto=?", (id_producto,)
        )
        conn.commit()
        registrar_auditoria(
            sesion.usuario_actual["id_usuario"], "Desactivó producto", "productos",
            f"Producto id={id_producto} desactivado.",
        )
    finally:
        conn.close()


def listar_productos(busqueda: str = "", id_categoria=None, solo_activos: bool = True) -> list:
    """
    Devuelve productos con su stock calculado (suma de lotes vivos) y
    la fecha de vencimiento más próxima entre sus lotes con stock > 0.
    Cualquier usuario logueado puede consultar esto (admin o empleado).
    """
    conn = get_connection()
    try:
        cur = conn.cursor()
        condiciones = []
        parametros = []

        if solo_activos:
            condiciones.append("p.estado = 'activo'")
        if busqueda:
            condiciones.append("(p.nombre LIKE ? OR p.codigo LIKE ?)")
            comodin = f"%{busqueda}%"
            parametros.extend([comodin, comodin])
        if id_categoria:
            condiciones.append("p.id_categoria = ?")
            parametros.append(id_categoria)

        where = f"WHERE {' AND '.join(condiciones)}" if condiciones else ""

        cur.execute(
            f"""
            SELECT p.*, c.nombre AS nombre_categoria,
                   COALESCE((SELECT SUM(l.cantidad_disponible)
                              FROM lotes l WHERE l.id_producto = p.id_producto), 0) AS stock_actual,
                   (SELECT MIN(l.fecha_vencimiento) FROM lotes l
                     WHERE l.id_producto = p.id_producto AND l.cantidad_disponible > 0) AS proximo_vencimiento
            FROM productos p
            LEFT JOIN categorias c ON c.id_categoria = p.id_categoria
            {where}
            ORDER BY p.nombre
            """,
            parametros,
        )
        return [dict(f) for f in cur.fetchall()]
    finally:
        conn.close()


def obtener_producto(id_producto) -> dict:
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute("SELECT * FROM productos WHERE id_producto = ?", (id_producto,))
        fila = cur.fetchone()
        return dict(fila) if fila else None
    finally:
        conn.close()
