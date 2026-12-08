"""
fechas.py
-----------
Convierte un filtro en palabras ("hoy", "esta semana", etc.) en un
rango de fechas concreto (fecha_inicio, fecha_fin), ambas incluidas,
en formato AAAA-MM-DD. Se usa en los reportes.
"""

from datetime import date, timedelta

FILTROS_DISPONIBLES = ["Hoy", "Ayer", "Esta semana", "Este mes", "Personalizado"]


def rango_fecha(filtro: str, fecha_inicio_personalizada: str = None,
                 fecha_fin_personalizada: str = None):
    hoy = date.today()

    if filtro == "Hoy":
        return hoy.isoformat(), hoy.isoformat()

    if filtro == "Ayer":
        ayer = hoy - timedelta(days=1)
        return ayer.isoformat(), ayer.isoformat()

    if filtro == "Esta semana":
        inicio_semana = hoy - timedelta(days=hoy.weekday())  # lunes
        return inicio_semana.isoformat(), hoy.isoformat()

    if filtro == "Este mes":
        inicio_mes = hoy.replace(day=1)
        return inicio_mes.isoformat(), hoy.isoformat()

    if filtro == "Personalizado":
        if not fecha_inicio_personalizada or not fecha_fin_personalizada:
            raise ValueError("Debes indicar fecha de inicio y fecha de fin.")
        return fecha_inicio_personalizada, fecha_fin_personalizada

    raise ValueError(f"Filtro de fecha desconocido: {filtro}")
