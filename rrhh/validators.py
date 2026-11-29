"""
VALIDADORES = controles de formato de un dato, reutilizables en modelos y formularios.

validar_cuil() aplica el algoritmo oficial del dígito verificador del CUIL/CUIT.
Se usa en el modelo (rrhh/models.py) y en el servicio validar_legajo().
"""
import re

from django.core.exceptions import ValidationError

# Prefijos válidos para personas humanas (CUIL). 23 y 24 se usan, además, como
# prefijos alternativos cuando el cálculo con 20 o 27 no da un dígito válido.
PREFIJOS_CUIL = ("20", "23", "24", "27")

# Pesos de las 10 primeras cifras en el algoritmo del dígito verificador.
PESOS = (5, 4, 3, 2, 7, 6, 5, 4, 3, 2)


def calcular_digito_verificador(primeras_diez_cifras):
    """
    Devuelve el dígito verificador (0 a 9) que corresponde a las 10 primeras
    cifras, o None si con ese prefijo no existe un dígito válido.
    """
    suma = sum(int(cifra) * peso for cifra, peso in zip(primeras_diez_cifras, PESOS))
    resto = suma % 11
    if resto == 0:
        return 0
    if resto == 1:
        return None  # daría 10: ese número no puede ser un CUIL con ese prefijo
    return 11 - resto


def validar_cuil(valor):
    """Lanza ValidationError si el CUIL no tiene 11 dígitos, prefijo y dígito verificador válidos."""
    if not re.fullmatch(r"\d{11}", valor or ""):
        raise ValidationError("El CUIL debe tener 11 dígitos, sin guiones ni espacios.")
    if valor[:2] not in PREFIJOS_CUIL:
        raise ValidationError("El CUIL debe comenzar con 20, 23, 24 o 27.")
    if calcular_digito_verificador(valor[:10]) != int(valor[10]):
        raise ValidationError("El CUIL no es válido: el dígito verificador no coincide.")
