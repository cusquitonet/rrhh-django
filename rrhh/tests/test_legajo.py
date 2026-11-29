"""Pruebas de HU1: legajos. Se ejecutan con: python manage.py test"""
from datetime import date

from django.contrib import admin
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.test import RequestFactory, TestCase

from rrhh.admin import UsuarioAdmin
from rrhh.models import LegajoEmpleado
from rrhh.services import validar_legajo


def crear_legajo(cuil="20123456786", activo=True):
    return LegajoEmpleado.objects.create(
        apellido_nombre="Perez Juan", cuil=cuil, fecha_ingreso=date(2024, 1, 1),
        sector_asignado="finanzas", activo=activo,
    )


class ModeloLegajoTests(TestCase):
    def test_full_clean_rechaza_cuil_invalido(self):
        legajo = LegajoEmpleado(
            apellido_nombre="Gomez Ana", cuil="20123456789",
            fecha_ingreso=date(2024, 1, 1), sector_asignado="comercializacion",
        )
        with self.assertRaises(ValidationError) as ctx:
            legajo.full_clean()
        self.assertIn("cuil", ctx.exception.message_dict)

    def test_cuil_duplicado_es_rechazado(self):
        crear_legajo()
        duplicado = LegajoEmpleado(
            apellido_nombre="Otro Nombre", cuil="20123456786",
            fecha_ingreso=date(2024, 1, 1), sector_asignado="comercializacion",
        )
        with self.assertRaises(ValidationError):
            duplicado.full_clean()


class ValidarLegajoTests(TestCase):
    def test_legajo_valido(self):
        legajo = crear_legajo()
        resultado = validar_legajo("20123456786")
        self.assertTrue(resultado.valido)
        self.assertEqual(resultado.legajo, legajo)

    def test_cuil_mal_formado(self):
        resultado = validar_legajo("20123456789")
        self.assertFalse(resultado.valido)
        self.assertIn("verificador", resultado.motivo)

    def test_legajo_inexistente(self):
        resultado = validar_legajo("20111111112")
        self.assertFalse(resultado.valido)
        self.assertIn("No existe", resultado.motivo)

    def test_legajo_de_baja(self):
        crear_legajo(activo=False)
        resultado = validar_legajo("20123456786")
        self.assertFalse(resultado.valido)
        self.assertIn("baja", resultado.motivo)


class UsuariosSinPermisosDirectosTests(TestCase):
    def test_formulario_de_usuario_no_ofrece_permisos_directos(self):
        superusuario = User.objects.create_superuser("admin", password="x")
        peticion = RequestFactory().get("/")
        peticion.user = superusuario
        usuario = User.objects.create_user("jefe1", password="x")

        campos = []
        for _, opciones in UsuarioAdmin(User, admin.site).get_fieldsets(peticion, usuario):
            campos.extend(opciones["fields"])

        self.assertNotIn("user_permissions", campos)
        self.assertIn("groups", campos)
