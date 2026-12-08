"""
sesion.py
---------
Guarda quién es el usuario que inició sesión, mientras la app está
abierta. Es un "singleton" sencillo: un solo objeto compartido por
toda la aplicación (no se guarda en la base de datos, vive solo en
memoria mientras el programa está corriendo).

Por qué esto y no pasar el usuario de función en función:
Muchas pantallas necesitan saber "¿quién soy?" y "¿qué rol tengo?"
(por ejemplo para mostrar u ocultar botones, o para registrar en
auditoría quién hizo cada acción). Tenerlo centralizado aquí evita
tener que pasar el usuario como parámetro por todos lados.
"""

usuario_actual = None  # se llena al hacer login exitoso


def iniciar_sesion(usuario_row):
    """
    Guarda el usuario logueado. `usuario_row` es la fila que devuelve
    la base de datos (con id_usuario, nombre_usuario, nombre_completo,
    id_rol, nombre_rol).
    """
    global usuario_actual
    usuario_actual = dict(usuario_row)


def cerrar_sesion():
    global usuario_actual
    usuario_actual = None


def hay_sesion_activa() -> bool:
    return usuario_actual is not None


def es_administrador() -> bool:
    if usuario_actual is None:
        return False
    return usuario_actual.get("nombre_rol") == "administrador"
