"""Pruebas del validador de CUIL. Se ejecutan con: python manage.py test"""
from django.core.exceptions import ValidationError
from django.test import SimpleTestCase

from rrhh.validators import calcular_digito_verificador, validar_cuil


class ValidarCuilTests(SimpleTestCase):
    def test_cuils_validos(self):
        for cuil in ("20123456786", "20111111112", "27201234560", "20303030302"):
            with self.subTest(cuil=cuil):
                validar_cuil(cuil)  # no debe lanzar error

    def test_digito_verificador_incorrecto(self):
        with self.assertRaises(ValidationError):
            validar_cuil("20123456789")

    def test_con_guiones_es_rechazado(self):
        with self.assertRaises(ValidationError):
            validar_cuil("20-12345678-6")

    def test_longitud_incorrecta(self):
        with self.assertRaises(ValidationError):
            validar_cuil("2012345678")

    def test_prefijo_invalido(self):
        with self.assertRaises(ValidationError):
            validar_cuil("99123456786")

    def test_resto_uno_no_tiene_digito(self):
        # 20 00000000 1 -> la suma da resto 1: no existe dígito verificador válido
        self.assertIsNone(calcular_digito_verificador("2000000001"))
