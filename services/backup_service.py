"""
backup_service.py
--------------------
Copia de seguridad de la base de datos SQLite. Como SQLite guarda
todo en un solo archivo (data/farmacia.db), "hacer un backup" es
simplemente copiar ese archivo a la carpeta backups/ con un nombre
que incluye la fecha y hora.

Restaurar es lo mismo al revés: reemplazar data/farmacia.db con el
contenido de un backup elegido. Por seguridad, ANTES de restaurar,
también se hace un backup del estado actual (por si el usuario se
arrepiente).
"""

import os
import shutil
from datetime import datetime

from config import DB_PATH, BACKUPS_DIR
from utils.permisos import requiere_rol
from utils import sesion
from services.auditoria_service import registrar as registrar_auditoria
from utils.validaciones import ValidacionError


@requiere_rol("administrador")
def crear_backup() -> str:
    if not os.path.exists(DB_PATH):
        raise ValidacionError("No se encontró la base de datos para respaldar.")

    marca_tiempo = datetime.now().strftime("%Y-%m-%d_%H%M%S")
    nombre_archivo = f"farmacia_{marca_tiempo}.db"
    ruta_destino = os.path.join(BACKUPS_DIR, nombre_archivo)

    # Si ya existe un backup con el mismo segundo exacto (poco común,
    # pero puede pasar si se crean dos backups muy seguidos), le
    # agregamos un sufijo para no sobreescribir el anterior.
    contador = 1
    while os.path.exists(ruta_destino):
        nombre_archivo = f"farmacia_{marca_tiempo}_{contador}.db"
        ruta_destino = os.path.join(BACKUPS_DIR, nombre_archivo)
        contador += 1

    shutil.copy2(DB_PATH, ruta_destino)

    registrar_auditoria(
        sesion.usuario_actual["id_usuario"], "Creó respaldo", "sistema",
        f"Respaldo guardado como '{nombre_archivo}'.",
    )
    return ruta_destino


def listar_backups() -> list:
    if not os.path.isdir(BACKUPS_DIR):
        return []
    archivos = [f for f in os.listdir(BACKUPS_DIR) if f.endswith(".db")]
    archivos.sort(reverse=True)
    resultado = []
    for nombre in archivos:
        ruta = os.path.join(BACKUPS_DIR, nombre)
        tamano_kb = os.path.getsize(ruta) / 1024
        resultado.append({"nombre": nombre, "ruta": ruta, "tamano_kb": tamano_kb})
    return resultado


@requiere_rol("administrador")
def restaurar_backup(ruta_backup: str):
    if not os.path.exists(ruta_backup):
        raise ValidacionError("El archivo de respaldo indicado no existe.")

    # Respaldamos el estado actual antes de sobrescribir, por seguridad.
    crear_backup()

    shutil.copy2(ruta_backup, DB_PATH)

    registrar_auditoria(
        sesion.usuario_actual["id_usuario"], "Restauró respaldo", "sistema",
        f"Base de datos restaurada desde '{os.path.basename(ruta_backup)}'.",
    )
