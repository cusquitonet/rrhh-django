"""Pruebas automáticas. Se ejecutan con: python manage.py test"""
from datetime import date, timedelta

from django.test import TestCase

from rrhh.models import LegajoEmpleado, CursoSeguridad, CapacitacionSeguridad
from rrhh.services import capacitacion_vigente, capacitaciones_por_vencer


class CapacitacionVigenteTests(TestCase):
    def setUp(self):
        self.empleado = LegajoEmpleado.objects.create(
            apellido_nombre="Perez Juan", cuil="20123456789",
            fecha_ingreso=date(2024, 1, 1), sector_asignado="Reciclado",
        )
        self.curso = CursoSeguridad.objects.create(nombre_curso="Manejo seguro de residuos peligrosos y EPP")

    def _capacitacion(self, vence_en_dias, aprobada=True):
        return CapacitacionSeguridad.objects.create(
            curso=self.curso, empleado=self.empleado,
            fecha_realizacion=date.today() - timedelta(days=300),
            fecha_vencimiento=date.today() + timedelta(days=vence_en_dias),
            estado_aprobacion=aprobada,
        )

    def test_vigente(self):
        self._capacitacion(vence_en_dias=100)
        self.assertTrue(capacitacion_vigente(self.empleado))

    def test_vencida(self):
        self._capacitacion(vence_en_dias=-1)
        self.assertFalse(capacitacion_vigente(self.empleado))

    def test_no_aprobada(self):
        self._capacitacion(vence_en_dias=100, aprobada=False)
        self.assertFalse(capacitacion_vigente(self.empleado))

    def test_por_vencer_en_30_dias(self):
        self._capacitacion(vence_en_dias=10)
        self.assertEqual(capacitaciones_por_vencer(30).count(), 1)
