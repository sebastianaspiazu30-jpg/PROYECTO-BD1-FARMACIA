"""
permisos.py
-----------
Verificación REAL de permisos, en Python, del lado del servidor
(en este caso, del lado de la app de escritorio). No basta con
ocultar un botón en la interfaz: si alguien llama a la función que
elimina un producto, esa función debe negarse a ejecutar si quien
la llama no es administrador, sin importar si el botón estaba
visible o no.

Uso típico dentro de un service:

    from utils.permisos import requiere_rol
    from utils import sesion

    @requiere_rol("administrador")
    def eliminar_producto(id_producto):
        ...

Si un empleado (sin permiso) llama a esa función, salta
PermisoDenegadoError en vez de ejecutar la acción.
"""

import functools
from utils import sesion


class PermisoDenegadoError(Exception):
    """Se lanza cuando el usuario actual no tiene permiso para una acción."""
    pass


def requiere_rol(*roles_permitidos):
    """
    Decorador. Ejemplo: @requiere_rol("administrador")
    Permite pasar varios roles si una acción la pueden hacer más de uno:
    @requiere_rol("administrador", "empleado")
    """
    def decorador(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            if not sesion.hay_sesion_activa():
                raise PermisoDenegadoError("No hay ninguna sesión iniciada.")

            rol_actual = sesion.usuario_actual.get("nombre_rol")
            if rol_actual not in roles_permitidos:
                raise PermisoDenegadoError(
                    f"No tienes permisos para realizar esta operación "
                    f"(rol actual: {rol_actual})."
                )
            return func(*args, **kwargs)
        return wrapper
    return decorador
