"""
CÁLCULO DE HORAS: reglas de jornada y horas extra (HU2).
Son funciones puras (sin base de datos), por eso son fáciles de probar.

Regla de la empresa: la jornada normal es de 8 horas; lo que pase de eso se
computa como hora extra. Se cuentan HORAS COMPLETAS (el dato es un entero, ver
diccionario de datos): 9 h 59 min trabajadas = 1 hora extra.

Si cambia la jornada normal, se modifica JORNADA_NORMAL_HORAS acá.
"""

JORNADA_NORMAL_HORAS = 8
# Tope de sentido común: una jornada más larga casi seguro es un error de carga.
JORNADA_MAXIMA_HORAS = 16


def minutos_trabajados(hora_ingreso, hora_egreso):
    """
    Minutos entre el ingreso y el egreso. Si el egreso es menor o igual que el
    ingreso se interpreta que el turno cruza la medianoche (turno noche).
    """
    entrada = hora_ingreso.hour * 60 + hora_ingreso.minute
    salida = hora_egreso.hour * 60 + hora_egreso.minute
    if salida <= entrada:
        salida += 24 * 60
    return salida - entrada


def calcular_horas_extra(hora_ingreso, hora_egreso):
    """Horas extra completas de la jornada (0 si no superó la jornada normal)."""
    exceso = minutos_trabajados(hora_ingreso, hora_egreso) - JORNADA_NORMAL_HORAS * 60
    return max(0, exceso) // 60
