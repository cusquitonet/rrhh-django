"""
SERVICIOS = reglas de negocio del sistema (las tareas del BPMN).
Son funciones comunes de Python, sin nada de pantallas. Así se pueden probar
y reutilizar desde el panel admin, desde futuras pantallas o desde reportes.

Regla de oro: si cambia una regla del negocio, se modifica ACÁ.
"""
from dataclasses import dataclass
from datetime import date, timedelta
from typing import Optional

from django.core.exceptions import ValidationError
from django.db.models import Max, Q
from django.utils import timezone

from .models import CapacitacionSeguridad, LegajoEmpleado, RegistroAsistencia
from .sectores import SECTORES_CRITICOS
from .validators import validar_cuil


@dataclass
class ResultadoValidacion:
    """Resultado de una validación: si es válido, el legajo encontrado y el motivo del rechazo."""
    valido: bool
    legajo: Optional[LegajoEmpleado] = None
    motivo: str = ""


def validar_legajo(cuil):
    """
    BPMN: tarea «Validar legajo del empleado» y compuerta «¿Legajo válido?» (HU1).
    Un legajo es válido si el CUIL es correcto, existe en el sistema y está activo.
    Si no lo es, `motivo` explica por qué (RR.HH. lo usa para regularizarlo).
    """
    try:
        validar_cuil(cuil)
    except ValidationError as error:
        return ResultadoValidacion(False, motivo=error.messages[0])

    legajo = LegajoEmpleado.objects.filter(cuil=cuil).first()
    if legajo is None:
        return ResultadoValidacion(False, motivo="No existe un legajo con ese CUIL.")
    if not legajo.activo:
        return ResultadoValidacion(False, legajo=legajo, motivo="El legajo está dado de baja.")
    return ResultadoValidacion(True, legajo=legajo)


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


# --- Puestos críticos y semáforo (HU3 · indicador 4) ---------------------------
DIAS_AVISO = 30  # un vencimiento dentro de estos días pone al empleado en amarillo


def es_puesto_critico(empleado):
    """True si el sector del empleado es de puesto crítico (ver rrhh/sectores.py)."""
    return empleado.sector_asignado in SECTORES_CRITICOS


def semaforo(vence_hasta, dias=DIAS_AVISO, hoy=None):
    """
    Semáforo del indicador 4 para un empleado en puesto crítico.
    `vence_hasta` es el vencimiento más lejano de sus capacitaciones vigentes (o None).
      rojo     -> no tiene ninguna capacitación vigente
      amarillo -> la vigente vence dentro de `dias` días
      verde    -> en regla
    """
    hoy = hoy or date.today()
    if vence_hasta is None:
        return "rojo"
    if vence_hasta <= hoy + timedelta(days=dias):
        return "amarillo"
    return "verde"


def situacion_empleado(empleado, dias=DIAS_AVISO, hoy=None):
    """Semáforo de UN empleado, o None si su sector no es de puesto crítico."""
    if not es_puesto_critico(empleado):
        return None
    hoy = hoy or date.today()
    vence = CapacitacionSeguridad.objects.filter(
        empleado=empleado, estado_aprobacion=True, fecha_vencimiento__gte=hoy
    ).aggregate(m=Max("fecha_vencimiento"))["m"]
    return semaforo(vence, dias, hoy)


def anotar_vencimiento_vigente(queryset=None, hoy=None):
    """
    Devuelve los empleados ACTIVOS de sectores críticos, cada uno con el atributo
    `vence_hasta` (vencimiento más lejano de sus capacitaciones aprobadas y vigentes,
    o None). Todo se resuelve en UNA sola consulta a la base.
    """
    hoy = hoy or date.today()
    if queryset is None:
        queryset = LegajoEmpleado.objects.all()
    return queryset.filter(activo=True, sector_asignado__in=SECTORES_CRITICOS).annotate(
        vence_hasta=Max(
            "capacitaciones__fecha_vencimiento",
            filter=Q(capacitaciones__estado_aprobacion=True, capacitaciones__fecha_vencimiento__gte=hoy),
        )
    )


def resumen_puestos_criticos(dias=DIAS_AVISO, hoy=None):
    """
    Indicador 4: (operarios habilitados ÷ operarios en puestos críticos) × 100.
    Devuelve conteos por color, el porcentaje y el semáforo global.
    """
    hoy = hoy or date.today()
    conteo = {"rojo": 0, "amarillo": 0, "verde": 0}
    for vence in anotar_vencimiento_vigente(hoy=hoy).values_list("vence_hasta", flat=True):
        conteo[semaforo(vence, dias, hoy)] += 1

    total = sum(conteo.values())
    habilitados = conteo["verde"] + conteo["amarillo"]
    porcentaje = round(habilitados * 100 / total, 1) if total else 100.0
    if conteo["rojo"]:
        global_ = "rojo"
    elif conteo["amarillo"]:
        global_ = "amarillo"
    else:
        global_ = "verde"
    return {**conteo, "total": total, "habilitados": habilitados,
            "porcentaje": porcentaje, "semaforo": global_}


# --- Horas extra: autorización e indicador 7 (HU2) -------------------------------
def resolver_horas_extra(queryset, usuario, aprobar):
    """
    BPMN: «Revisar y autorizar horas extra» / «Registrar horas extra autorizadas».
    Autoriza (aprobar=True) o rechaza (aprobar=False) las horas extra PENDIENTES del
    queryset, dejando registrado quién decidió y cuándo. Los registros sin horas
    extra o ya resueltos se ignoran. Devuelve (resueltos, ignorados).
    """
    total = queryset.count()
    ahora = timezone.now()
    resueltos = queryset.filter(
        horas_extra__gt=0, autorizacion_horas_extra__isnull=True
    ).update(
        autorizacion_horas_extra=aprobar, autorizado_por=usuario,
        fecha_autorizacion=ahora, fecha_modificacion=ahora,  # update() no activa auto_now
    )
    return resueltos, total - resueltos


def resumen_horas_extra(anio, mes, hoy=None):
    """
    Indicador 7: (empleados con horas extra autorizadas ÷ empleados con horas extra
    detectadas) × 100. Un empleado cuenta como autorizado si TODAS sus horas extra
    del mes fueron autorizadas.
    Semáforo: rojo = hay horas rechazadas o pendientes con el mes ya cerrado;
    amarillo = hay pendientes dentro del plazo; verde = todo autorizado.
    """
    hoy = hoy or date.today()
    inicio = date(anio, mes, 1)
    fin = date(anio + 1, 1, 1) if mes == 12 else date(anio, mes + 1, 1)

    base = RegistroAsistencia.objects.filter(
        fecha__gte=inicio, fecha__lt=fin, horas_extra__gt=0
    ).order_by()  # order_by() vacío: el orden por defecto rompería el distinct()
    sin_autorizar = Q(autorizacion_horas_extra__isnull=True) | Q(autorizacion_horas_extra=False)

    detectados = base.values("empleado").distinct().count()
    no_autorizados = base.filter(sin_autorizar).values("empleado").distinct().count()
    pendientes = base.filter(autorizacion_horas_extra__isnull=True).count()
    rechazadas = base.filter(autorizacion_horas_extra=False).count()

    mes_cerrado = hoy >= fin
    if rechazadas or (pendientes and mes_cerrado):
        color = "rojo"
    elif pendientes:
        color = "amarillo"
    else:
        color = "verde"
    porcentaje = round((detectados - no_autorizados) * 100 / detectados, 1) if detectados else 100.0
    return {"empleados_con_horas_extra": detectados, "empleados_autorizados": detectados - no_autorizados,
            "registros_pendientes": pendientes, "registros_rechazados": rechazadas,
            "porcentaje": porcentaje, "semaforo": color}


# --- Próximos pasos (se irán completando en las siguientes etapas) -------------
# def generar_reporte_mensual(anio, mes): ... -> indicador 1 (≤ 3 s)
