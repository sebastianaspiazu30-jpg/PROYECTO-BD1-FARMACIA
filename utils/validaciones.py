"""
validaciones.py
------------------
Funciones de validación reutilizables entre distintos services
(productos, inventario, compras, ventas, gastos...). Centralizarlas
acá evita que cada archivo reescriba su propia versión del "¿esta
fecha es válida?" o "¿este número es positivo?".
"""

import re
from datetime import date


class ValidacionError(Exception):
    pass


def validar_fecha_iso(fecha_texto: str, permitir_pasado: bool = False,
                       nombre_campo: str = "fecha") -> str:
    if not fecha_texto or not re.match(r"^\d{4}-\d{2}-\d{2}$", fecha_texto.strip()):
        raise ValidacionError(f"El campo '{nombre_campo}' debe tener el formato AAAA-MM-DD.")
    try:
        fecha = date.fromisoformat(fecha_texto.strip())
    except ValueError:
        raise ValidacionError(f"El campo '{nombre_campo}' tiene una fecha inválida.")
    if not permitir_pasado and fecha < date.today():
        raise ValidacionError(f"El campo '{nombre_campo}' no puede ser una fecha pasada.")
    return fecha_texto.strip()


def validar_entero_positivo(valor, nombre_campo: str) -> int:
    try:
        numero = int(valor)
    except (TypeError, ValueError):
        raise ValidacionError(f"El campo '{nombre_campo}' debe ser un número entero.")
    if numero <= 0:
        raise ValidacionError(f"El campo '{nombre_campo}' debe ser mayor a cero.")
    return numero


def validar_numero_no_negativo(valor, nombre_campo: str) -> float:
    try:
        numero = float(valor)
    except (TypeError, ValueError):
        raise ValidacionError(f"El campo '{nombre_campo}' debe ser un número.")
    if numero < 0:
        raise ValidacionError(f"El campo '{nombre_campo}' no puede ser negativo.")
    return numero


def validar_texto_no_vacio(valor, nombre_campo: str) -> str:
    if not valor or not str(valor).strip():
        raise ValidacionError(f"El campo '{nombre_campo}' es obligatorio.")
    return str(valor).strip()
