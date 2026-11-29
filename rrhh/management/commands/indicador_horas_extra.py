"""
Comando:  python manage.py indicador_horas_extra [--anio 2026] [--mes 11]

Calcula el INDICADOR 7 del TP (horas extra autorizadas) para un mes.
Sin argumentos usa el mes actual.
"""
from datetime import date

from django.core.management.base import BaseCommand

from rrhh.services import resumen_horas_extra


class Command(BaseCommand):
    help = "Calcula el indicador 7 (horas extra autorizadas) de un mes."

    def add_arguments(self, parser):
        parser.add_argument("--anio", type=int, default=date.today().year)
        parser.add_argument("--mes", type=int, default=date.today().month)

    def handle(self, *args, **options):
        r = resumen_horas_extra(options["anio"], options["mes"])
        self.stdout.write(
            f"Horas extra {options['mes']:02d}/{options['anio']}: "
            f"{r['empleados_autorizados']} de {r['empleados_con_horas_extra']} empleados autorizados "
            f"({r['porcentaje']} %) | pendientes: {r['registros_pendientes']} | "
            f"rechazadas: {r['registros_rechazados']} | semáforo: {r['semaforo'].upper()}"
        )
