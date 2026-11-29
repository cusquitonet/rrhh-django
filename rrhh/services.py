"""
SERVICIOS = reglas de negocio del sistema (las tareas del BPMN).
Son funciones comunes de Python, sin nada de pantallas. Así se pueden probar
y reutilizar desde el panel admin, desde futuras pantallas o desde reportes.

Regla de oro: si cambia una regla del negocio, se modifica ACÁ.
"""
from datetime import date, timedelta

from .models import CapacitacionSeguridad


def capacitacion_vigente(empleado, curso=None, hoy=None):
    """
    BPMN: compuerta «¿Capacitación vigente?» (HU3).
    Devuelve True si el empleado tiene al menos una capacitación APROBADA
    cuyo vencimiento no pasó. Si se indica un curso, solo mira ese curso.
    """
    hoy = hoy or date.today()
    qs = CapacitacionSeguridad.objects.filter(
        empleado=empleado, estado_aprobacion=True, fecha_vencimiento__gte=hoy
    )
    if curso is not None:
        qs = qs.filter(curso=curso)
    return qs.exists()


def capacitaciones_por_vencer(dias=30, hoy=None):
    """
    Semáforo del indicador 4: capacitaciones aprobadas que vencen dentro de
    los próximos `dias` días (amarillo).
    """
    hoy = hoy or date.today()
    limite = hoy + timedelta(days=dias)
    return CapacitacionSeguridad.objects.filter(
        estado_aprobacion=True, fecha_vencimiento__gte=hoy, fecha_vencimiento__lte=limite
    ).select_related("empleado", "curso")


def capacitaciones_vencidas(hoy=None):
    """Semáforo del indicador 4 (rojo): capacitaciones aprobadas ya vencidas."""
    hoy = hoy or date.today()
    return CapacitacionSeguridad.objects.filter(
        estado_aprobacion=True, fecha_vencimiento__lt=hoy
    ).select_related("empleado", "curso")


# --- Próximos pasos (se irán completando en las siguientes etapas) -------------
# def validar_legajo(cuil): ...             -> HU1, compuerta «¿Legajo válido?»
# def calcular_horas_extra(registro): ...   -> HU2, tarea «Calcular horas trabajadas»
# def autorizar_horas_extra(registro): ...  -> HU2, tarea «Revisar y autorizar horas extra»
# def generar_reporte_mensual(anio, mes): ... -> indicador 1 (≤ 3 s)
