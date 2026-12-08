"""
main.py
-------
Punto de entrada de la aplicación.

Etapa 1: aseguraba que la base de datos existiera.
Etapa 2: ahora además abre la ventana de login. Si el login es
exitoso, se guarda la sesión, se registra en auditoría y se muestra
el sistema (dashboard) dentro de la misma ventana.
"""

from database.migrations import run_migrations
from config import DB_PATH, APP_NAME
from services.auditoria_service import registrar as registrar_auditoria


def _al_iniciar_sesion(usuario, ventana_login):
    registrar_auditoria(
        id_usuario=usuario["id_usuario"],
        accion="Inicio de sesión",
        modulo="autenticacion",
        descripcion=f"Usuario '{usuario['nombre_usuario']}' inició sesión.",
    )
    from ui.dashboard import abrir_dashboard
    return abrir_dashboard(usuario, ventana_login)


def main():
    print(f"=== {APP_NAME} ===")
    print(f"Base de datos: {DB_PATH}")
    run_migrations()

    from ui.login import abrir_login
    abrir_login(_al_iniciar_sesion)


if __name__ == "__main__":
    main()
