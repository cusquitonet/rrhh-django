"""Pruebas del cálculo de horas extra. Se ejecutan con: python manage.py test"""
from datetime import time

from django.test import SimpleTestCase

from rrhh.horario import calcular_horas_extra, minutos_trabajados


class HorarioTests(SimpleTestCase):
    def test_minutos_trabajados(self):
        self.assertEqual(minutos_trabajados(time(6, 0), time(14, 0)), 480)

    def test_jornada_normal_sin_horas_extra(self):
        self.assertEqual(calcular_horas_extra(time(6, 0), time(14, 0)), 0)

    def test_menos_de_8_horas(self):
        self.assertEqual(calcular_horas_extra(time(8, 0), time(15, 0)), 0)

    def test_una_hora_extra_exacta(self):
        self.assertEqual(calcular_horas_extra(time(6, 0), time(15, 0)), 1)

    def test_se_cuentan_horas_completas(self):
        # 9 h 59 min -> 1 hora extra; 10 h -> 2
        self.assertEqual(calcular_horas_extra(time(6, 0), time(15, 59)), 1)
        self.assertEqual(calcular_horas_extra(time(6, 0), time(16, 0)), 2)

    def test_menos_de_una_hora_de_exceso_no_cuenta(self):
        self.assertEqual(calcular_horas_extra(time(6, 0), time(14, 59)), 0)

    def test_turno_noche_cruza_la_medianoche(self):
        # 22:00 a 07:00 = 9 horas -> 1 hora extra
        self.assertEqual(minutos_trabajados(time(22, 0), time(7, 0)), 540)
        self.assertEqual(calcular_horas_extra(time(22, 0), time(7, 0)), 1)
