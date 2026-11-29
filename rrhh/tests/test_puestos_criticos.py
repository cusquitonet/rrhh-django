"""Pruebas de HU3: puestos críticos y semáforo. Se ejecutan con: python manage.py test"""
import itertools
from datetime import date, timedelta

from django.core.exceptions import ValidationError
from django.test import SimpleTestCase, TestCase

from rrhh.models import CapacitacionSeguridad, CursoSeguridad, LegajoEmpleado
from rrhh.validators import calcular_digito_verificador
from rrhh.services import (
    es_puesto_critico, resumen_puestos_criticos, semaforo, situacion_empleado,
)

HOY = date(2026, 11, 29)


def cuiles_validos():
    """Genera CUILs distintos y con dígito verificador correcto."""
    for numero in itertools.count(10000000):
        base = f"20{numero:08d}"
        digito = calcular_digito_verificador(base)
        if digito is not None:
            yield base + str(digito)


class SemaforoTests(SimpleTestCase):
    def test_rojo_sin_capacitacion(self):
        self.assertEqual(semaforo(None, hoy=HOY), "rojo")

    def test_amarillo_si_vence_en_30_dias(self):
        self.assertEqual(semaforo(HOY + timedelta(days=30), hoy=HOY), "amarillo")

    def test_verde_si_vence_despues_de_30_dias(self):
        self.assertEqual(semaforo(HOY + timedelta(days=31), hoy=HOY), "verde")


class PuestosCriticosTests(TestCase):
    def setUp(self):
        self.cuiles = cuiles_validos()
        self.curso = CursoSeguridad.objects.create(nombre_curso="Manejo seguro de plomo y ácido")

    def empleado(self, sector, activo=True):
        return LegajoEmpleado.objects.create(
            apellido_nombre="Empleado Prueba", cuil=next(self.cuiles),
            fecha_ingreso=date(2024, 1, 1), sector_asignado=sector, activo=activo,
        )

    def capacitar(self, empleado, vence_en_dias, aprobada=True):
        return CapacitacionSeguridad.objects.create(
            curso=self.curso, empleado=empleado,
            fecha_realizacion=HOY - timedelta(days=200),
            fecha_vencimiento=HOY + timedelta(days=vence_en_dias),
            estado_aprobacion=aprobada,
        )

    def test_sectores_criticos(self):
        for sector in ("molienda", "fundicion", "refino", "logistica", "mantenimiento"):
            self.assertTrue(es_puesto_critico(self.empleado(sector)), sector)
        self.assertFalse(es_puesto_critico(self.empleado("finanzas")))

    def test_situacion_de_un_empleado(self):
        crit = self.empleado("fundicion")
        self.assertEqual(situacion_empleado(crit, hoy=HOY), "rojo")
        self.capacitar(crit, vence_en_dias=10)
        self.assertEqual(situacion_empleado(crit, hoy=HOY), "amarillo")
        self.assertIsNone(situacion_empleado(self.empleado("finanzas"), hoy=HOY))

    def test_resumen_indicador_4(self):
        verde = self.empleado("molienda"); self.capacitar(verde, 200)
        amarillo = self.empleado("refino"); self.capacitar(amarillo, 10)
        self.empleado("fundicion")                      # rojo: sin capacitación
        self.empleado("finanzas")                       # no cuenta: sector no crítico
        r = resumen_puestos_criticos(hoy=HOY)
        self.assertEqual((r["verde"], r["amarillo"], r["rojo"], r["total"]), (1, 1, 1, 3))
        self.assertEqual(r["porcentaje"], 66.7)
        self.assertEqual(r["semaforo"], "rojo")

    def test_empleados_de_baja_no_cuentan(self):
        self.empleado("molienda", activo=False)
        self.assertEqual(resumen_puestos_criticos(hoy=HOY)["total"], 0)

    def test_capacitacion_no_aprobada_o_vencida_no_habilita(self):
        a = self.empleado("molienda"); self.capacitar(a, 100, aprobada=False)
        b = self.empleado("refino"); self.capacitar(b, -5)
        self.assertEqual(situacion_empleado(a, hoy=HOY), "rojo")
        self.assertEqual(situacion_empleado(b, hoy=HOY), "rojo")

    def test_no_se_puede_reasignar_a_puesto_critico_sin_capacitacion(self):
        e = self.empleado("finanzas")
        e.sector_asignado = "fundicion"
        with self.assertRaises(ValidationError) as ctx:
            e.full_clean()
        self.assertIn("sector_asignado", ctx.exception.message_dict)

    def test_se_puede_reasignar_con_capacitacion_vigente(self):
        e = self.empleado("finanzas")
        CapacitacionSeguridad.objects.create(
            curso=self.curso, empleado=e,
            fecha_realizacion=date.today() - timedelta(days=10),
            fecha_vencimiento=date.today() + timedelta(days=300), estado_aprobacion=True,
        )
        e.sector_asignado = "fundicion"
        e.full_clean()  # no debe lanzar error

    def test_legajo_nuevo_en_puesto_critico_puede_crearse(self):
        nuevo = LegajoEmpleado(
            apellido_nombre="Nuevo Ingreso", cuil="20111111112",
            fecha_ingreso=date(2026, 11, 1), sector_asignado="molienda",
        )
        nuevo.full_clean()  # no debe lanzar error: queda en rojo hasta capacitarse
