"""Pruebas de los roles. Se ejecutan con: python manage.py test"""
from django.contrib.auth.models import Group
from django.core.management import call_command
from django.test import TestCase


class RolesTests(TestCase):
    def setUp(self):
        call_command("crear_roles", verbosity=0)

    def permisos(self, rol):
        grupo = Group.objects.get(name=rol)
        return set(grupo.permissions.values_list("codename", flat=True))

    def test_se_crean_los_cinco_roles(self):
        self.assertEqual(Group.objects.count(), 5)

    def test_finanzas_solo_puede_ver(self):
        permisos = self.permisos("Finanzas")
        self.assertIn("view_registroasistencia", permisos)
        self.assertNotIn("change_registroasistencia", permisos)

    def test_jefe_de_planta_carga_asistencia_pero_no_legajos(self):
        permisos = self.permisos("Jefe de planta")
        self.assertIn("add_registroasistencia", permisos)
        self.assertNotIn("change_legajoempleado", permisos)

    def test_seguridad_gestiona_capacitaciones(self):
        permisos = self.permisos("Seguridad e Higiene")
        self.assertIn("change_capacitacionseguridad", permisos)
        self.assertNotIn("change_registroasistencia", permisos)

    def test_ejecutar_dos_veces_no_duplica(self):
        call_command("crear_roles", verbosity=0)
        self.assertEqual(Group.objects.count(), 5)

    def test_pantalla_de_alertas_visible_para_seguridad_y_rrhh(self):
        self.assertIn("view_alertapuestocritico", self.permisos("Seguridad e Higiene"))
        self.assertIn("view_alertapuestocritico", self.permisos("Recursos Humanos"))
        self.assertNotIn("view_alertapuestocritico", self.permisos("Finanzas"))

    def test_solo_el_jefe_de_planta_puede_autorizar_horas_extra(self):
        self.assertIn("autorizar_registroasistencia", self.permisos("Jefe de planta"))
        for rol in ("Recursos Humanos", "Seguridad e Higiene", "Finanzas", "Operario"):
            self.assertNotIn("autorizar_registroasistencia", self.permisos(rol))
