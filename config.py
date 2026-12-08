"""
config.py
---------
Configuración central de la aplicación. Aquí viven todas las rutas y
constantes que otros módulos necesitan, para no tener valores sueltos
("mágicos") repartidos por el código.
"""

import os

# Carpeta raíz del proyecto (donde está este archivo)
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Carpeta y archivo de la base de datos SQLite
DATA_DIR = os.path.join(BASE_DIR, "data")
DB_PATH = os.path.join(DATA_DIR, "farmacia.db")

# Carpeta de respaldos
BACKUPS_DIR = os.path.join(BASE_DIR, "backups")

# Nombre de la aplicación (para títulos de ventana, etc.)
APP_NAME = "Farmacia Lauren - Sistema de Gestión"

# Días de anticipación para considerar un lote "próximo a vencer".
# Configurable: si el negocio quiere que la alerta salte antes o después,
# solo se cambia este número.
DIAS_PROXIMO_A_VENCER = 30

# Roles válidos del sistema
ROL_ADMINISTRADOR = "administrador"
ROL_EMPLEADO = "empleado"

# Métodos de pago aceptados
METODOS_PAGO = ["efectivo", "qr", "tarjeta"]

# Aseguramos que existan las carpetas necesarias al importar config
os.makedirs(DATA_DIR, exist_ok=True)
os.makedirs(BACKUPS_DIR, exist_ok=True)
