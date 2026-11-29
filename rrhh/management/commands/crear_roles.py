"""
Comando:  python manage.py crear_roles

Crea (o actualiza) los grupos de usuarios definidos en rrhh/roles.py.
Se puede ejecutar todas las veces que haga falta: no duplica nada.
"""
from django.contrib.auth.models import Group, Permission
from django.core.management.base import BaseCommand

from rrhh.roles import ROLES


class Command(BaseCommand):
    help = "Crea los grupos de permisos (roles) del sistema de RR.HH."

    def handle(self, *args, **options):
        for nombre_rol, tablas in ROLES.items():
            grupo, creado = Group.objects.get_or_create(name=nombre_rol)

            permisos = []
            for modelo, acciones in tablas.items():
                for accion in acciones:
                    codename = f"{accion}_{modelo}"  # ej: view_legajoempleado
                    permisos.append(
                        Permission.objects.get(content_type__app_label="rrhh", codename=codename)
                    )

            grupo.permissions.set(permisos)  # reemplaza los permisos anteriores
            estado = "creado" if creado else "actualizado"
            self.stdout.write(self.style.SUCCESS(f"Rol '{nombre_rol}' {estado} ({len(permisos)} permisos)"))
