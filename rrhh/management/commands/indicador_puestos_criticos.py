"""
Comando:  python manage.py indicador_puestos_criticos

Calcula el INDICADOR 4 del TP (operarios con capacitación vigente en puestos
críticos) y lista a quienes no están en regla. Sirve para el registro diario
del mecanismo de control (docs/control/indicadores-control.md).
"""
from django.core.management.base import BaseCommand

from rrhh.services import anotar_vencimiento_vigente, resumen_puestos_criticos, semaforo


class Command(BaseCommand):
    help = "Calcula el indicador 4 (capacitación vigente en puestos críticos)."

    def handle(self, *args, **options):
        r = resumen_puestos_criticos()
        self.stdout.write(
            f"Operarios en puestos críticos: {r['total']} | habilitados: {r['habilitados']} "
            f"({r['porcentaje']} %) | semáforo: {r['semaforo'].upper()}"
        )
        for empleado in anotar_vencimiento_vigente().order_by("apellido_nombre"):
            color = semaforo(empleado.vence_hasta)
            if color != "verde":
                hasta = empleado.vence_hasta or "sin capacitación vigente"
                self.stdout.write(f"  [{color.upper()}] {empleado.apellido_nombre} "
                                  f"({empleado.get_sector_asignado_display()}): {hasta}")
