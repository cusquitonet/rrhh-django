"""Pruebas de HU2: asistencia y horas extra. Se ejecutan con: python manage.py test"""
from datetime import date, time

from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.test import TestCase

from rrhh.models import LegajoEmpleado, RegistroAsistencia
from rrhh.services import resolver_horas_extra, resumen_horas_extra


class AsistenciaBase(TestCase):
    def setUp(self):
        self.e1 = LegajoEmpleado.objects.create(
            apellido_nombre="Perez Juan", cuil="20123456786",
            fecha_ingreso=date(2024, 1, 1), sector_asignado="molienda")
        self.e2 = LegajoEmpleado.objects.create(
            apellido_nombre="Gomez Ana", cuil="20111111112",
            fecha_ingreso=date(2024, 1, 1), sector_asignado="fundicion")
        self.jefe = User.objects.create_user("jefe1", password="x")

    def fichar(self, empleado, dia, ingreso, egreso, estado="presente"):
        return RegistroAsistencia.objects.create(
            empleado=empleado, fecha=date(2026, 11, dia), estado_asistencia=estado,
            hora_ingreso=ingreso, hora_egreso=egreso)


class CalculoAutomaticoTests(AsistenciaBase):
    def test_las_horas_extra_se_calculan_al_guardar(self):
        r = self.fichar(self.e1, 2, time(6, 0), time(15, 30))   # 9,5 h -> 1 extra
        self.assertEqual(r.horas_extra, 1)

    def test_jornada_normal_no_genera_horas_extra(self):
        self.assertEqual(self.fichar(self.e1, 3, time(6, 0), time(14, 0)).horas_extra, 0)

    def test_egreso_sin_ingreso_es_rechazado(self):
        r = RegistroAsistencia(empleado=self.e1, fecha=date(2026, 11, 4), hora_egreso=time(14, 0))
        with self.assertRaises(ValidationError):
            r.full_clean()

    def test_ausente_no_puede_tener_fichajes(self):
        r = RegistroAsistencia(empleado=self.e1, fecha=date(2026, 11, 4), estado_asistencia="ausente_injustificado",
                               hora_ingreso=time(6, 0), hora_egreso=time(14, 0))
        with self.assertRaises(ValidationError):
            r.full_clean()

    def test_jornada_de_mas_de_16_horas_es_rechazada(self):
        r = RegistroAsistencia(empleado=self.e1, fecha=date(2026, 11, 4),
                               hora_ingreso=time(6, 0), hora_egreso=time(6, 0))  # 24 h
        with self.assertRaises(ValidationError):
            r.full_clean()

    def test_un_solo_registro_por_empleado_y_dia(self):
        self.fichar(self.e1, 5, time(6, 0), time(14, 0))
        duplicado = RegistroAsistencia(empleado=self.e1, fecha=date(2026, 11, 5), hora_ingreso=time(7, 0))
        with self.assertRaises(ValidationError):
            duplicado.full_clean()


class AutorizacionTests(AsistenciaBase):
    def test_autorizar_deja_registro_de_quien_y_cuando(self):
        r = self.fichar(self.e1, 2, time(6, 0), time(16, 0))
        resueltos, ignorados = resolver_horas_extra(RegistroAsistencia.objects.all(), self.jefe, True)
        r.refresh_from_db()
        self.assertEqual((resueltos, ignorados), (1, 0))
        self.assertTrue(r.autorizacion_horas_extra)
        self.assertEqual(r.autorizado_por, self.jefe)
        self.assertIsNotNone(r.fecha_autorizacion)

    def test_sin_horas_extra_se_ignora(self):
        self.fichar(self.e1, 2, time(6, 0), time(14, 0))
        self.assertEqual(resolver_horas_extra(RegistroAsistencia.objects.all(), self.jefe, True), (0, 1))

    def test_una_decision_tomada_no_se_pisa(self):
        self.fichar(self.e1, 2, time(6, 0), time(16, 0))
        resolver_horas_extra(RegistroAsistencia.objects.all(), self.jefe, False)       # rechaza
        resueltos, ignorados = resolver_horas_extra(RegistroAsistencia.objects.all(), self.jefe, True)
        self.assertEqual((resueltos, ignorados), (0, 1))
        self.assertFalse(RegistroAsistencia.objects.get().autorizacion_horas_extra)


class Indicador7Tests(AsistenciaBase):
    def test_pendientes_en_mes_en_curso_es_amarillo(self):
        self.fichar(self.e1, 2, time(6, 0), time(16, 0))
        r = resumen_horas_extra(2026, 11, hoy=date(2026, 11, 20))
        self.assertEqual((r["porcentaje"], r["semaforo"]), (0.0, "amarillo"))

    def test_pendientes_con_mes_cerrado_es_rojo(self):
        self.fichar(self.e1, 2, time(6, 0), time(16, 0))
        self.assertEqual(resumen_horas_extra(2026, 11, hoy=date(2026, 12, 2))["semaforo"], "rojo")

    def test_todo_autorizado_es_verde_y_100(self):
        self.fichar(self.e1, 2, time(6, 0), time(16, 0))
        self.fichar(self.e2, 2, time(6, 0), time(15, 0))
        resolver_horas_extra(RegistroAsistencia.objects.all(), self.jefe, True)
        r = resumen_horas_extra(2026, 11, hoy=date(2026, 12, 2))
        self.assertEqual((r["porcentaje"], r["semaforo"]), (100.0, "verde"))

    def test_horas_rechazadas_es_rojo_y_baja_el_porcentaje(self):
        self.fichar(self.e1, 2, time(6, 0), time(16, 0))
        self.fichar(self.e2, 2, time(6, 0), time(15, 0))
        resolver_horas_extra(RegistroAsistencia.objects.filter(empleado=self.e1), self.jefe, True)
        resolver_horas_extra(RegistroAsistencia.objects.filter(empleado=self.e2), self.jefe, False)
        r = resumen_horas_extra(2026, 11, hoy=date(2026, 11, 20))
        self.assertEqual((r["porcentaje"], r["semaforo"]), (50.0, "rojo"))

    def test_mes_sin_horas_extra_es_100_verde(self):
        r = resumen_horas_extra(2026, 11, hoy=date(2026, 12, 2))
        self.assertEqual((r["porcentaje"], r["semaforo"]), (100.0, "verde"))
