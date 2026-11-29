"""
PANEL DE ADMINISTRACIÓN: pantallas listas para cargar y consultar datos.
Se accede en http://localhost:8000/admin
Acá se decide qué columnas se ven, qué se puede buscar y filtrar.
"""
from datetime import date, timedelta

from django.contrib import admin, messages
from django.contrib.auth.admin import UserAdmin
from django.contrib.auth.models import User
from django.db.models import F

from .models import (
    AlertaPuestoCritico, CapacitacionSeguridad, CursoSeguridad, LegajoEmpleado, RegistroAsistencia,
)
from .services import (
    DIAS_AVISO, anotar_vencimiento_vigente, resolver_horas_extra, resumen_puestos_criticos,
    semaforo, situacion_empleado,
)

ETIQUETAS_SEMAFORO = {
    "rojo": "🔴 Sin capacitación vigente",
    "amarillo": "🟡 Vence pronto",
    "verde": "🟢 En regla",
}


@admin.register(LegajoEmpleado)
class LegajoEmpleadoAdmin(admin.ModelAdmin):
    list_display = ("apellido_nombre", "cuil", "sector_asignado", "fecha_ingreso", "activo", "seguridad")
    search_fields = ("apellido_nombre", "cuil")
    list_filter = ("sector_asignado", "activo")
    actions = ["dar_de_baja", "reactivar"]

    @admin.display(description="Seguridad")
    def seguridad(self, obj):
        """Semáforo de capacitación (solo para sectores de puesto crítico)."""
        situacion = situacion_empleado(obj)
        return ETIQUETAS_SEMAFORO[situacion] if situacion else "—"

    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
        if situacion_empleado(obj) == "rojo":
            self.message_user(
                request,
                "Atención: este empleado está en un puesto crítico sin capacitación de seguridad vigente.",
                messages.WARNING,
            )

    # permissions=["change"]: solo ven estas acciones quienes pueden modificar legajos.
    @admin.action(description="Dar de baja los legajos seleccionados", permissions=["change"])
    def dar_de_baja(self, request, queryset):
        cantidad = queryset.update(activo=False)
        self.message_user(request, f"{cantidad} legajo(s) dado(s) de baja.", messages.SUCCESS)

    @admin.action(description="Reactivar los legajos seleccionados", permissions=["change"])
    def reactivar(self, request, queryset):
        cantidad = queryset.update(activo=True)
        self.message_user(request, f"{cantidad} legajo(s) reactivado(s).", messages.SUCCESS)


@admin.register(CursoSeguridad)
class CursoSeguridadAdmin(admin.ModelAdmin):
    list_display = ("nombre_curso",)
    search_fields = ("nombre_curso",)


@admin.register(CapacitacionSeguridad)
class CapacitacionSeguridadAdmin(admin.ModelAdmin):
    list_display = ("empleado", "curso", "fecha_realizacion", "fecha_vencimiento", "estado_aprobacion")
    list_filter = ("curso", "estado_aprobacion")
    search_fields = ("empleado__apellido_nombre", "empleado__cuil")
    autocomplete_fields = ("empleado", "curso")
    date_hierarchy = "fecha_vencimiento"


class HorasExtraFilter(admin.SimpleListFilter):
    """Filtro lateral: estado de la autorización de las horas extra."""
    title = "horas extra"
    parameter_name = "horas_extra_estado"

    def lookups(self, request, model_admin):
        return [("pendientes", "⏳ Pendientes de autorización"),
                ("autorizadas", "✅ Autorizadas"),
                ("rechazadas", "❌ Rechazadas")]

    def queryset(self, request, queryset):
        con_horas = queryset.filter(horas_extra__gt=0)
        if self.value() == "pendientes":
            return con_horas.filter(autorizacion_horas_extra__isnull=True)
        if self.value() == "autorizadas":
            return con_horas.filter(autorizacion_horas_extra=True)
        if self.value() == "rechazadas":
            return con_horas.filter(autorizacion_horas_extra=False)
        return queryset


@admin.register(RegistroAsistencia)
class RegistroAsistenciaAdmin(admin.ModelAdmin):
    """
    HU2: carga de asistencia. Las horas extra se CALCULAN solas a partir del ingreso y
    el egreso, y solo se autorizan o rechazan con las acciones de la lista
    (permiso exclusivo del Jefe de planta).
    """
    list_display = ("empleado", "fecha", "estado_asistencia", "hora_ingreso", "hora_egreso",
                    "horas_extra", "estado_horas_extra")
    list_filter = ("estado_asistencia", HorasExtraFilter, "fecha")
    list_select_related = ("empleado",)
    search_fields = ("empleado__apellido_nombre", "empleado__cuil")
    autocomplete_fields = ("empleado",)
    date_hierarchy = "fecha"
    actions = ["autorizar_horas_extra", "rechazar_horas_extra"]
    readonly_fields = ("horas_extra", "autorizacion_horas_extra", "autorizado_por",
                       "fecha_autorizacion", "fecha_modificacion")

    def get_readonly_fields(self, request, obj=None):
        campos = list(self.readonly_fields)
        # Una vez decidida la autorización, el fichaje no se modifica (auditoría).
        if obj and obj.autorizacion_horas_extra is not None:
            campos += ["empleado", "fecha", "estado_asistencia", "hora_ingreso", "hora_egreso"]
        return campos

    @admin.display(description="Horas extra: estado")
    def estado_horas_extra(self, obj):
        if obj.horas_extra == 0:
            return "—"
        if obj.autorizacion_horas_extra is None:
            return "⏳ Pendiente"
        return "✅ Autorizadas" if obj.autorizacion_horas_extra else "❌ Rechazadas"

    # --- Acciones de autorización (permiso propio: autorizar_registroasistencia) ---
    def has_autorizar_permission(self, request):
        return request.user.has_perm("rrhh.autorizar_registroasistencia")

    def _resolver(self, request, queryset, aprobar):
        resueltos, ignorados = resolver_horas_extra(queryset, request.user, aprobar)
        accion = "autorizadas" if aprobar else "rechazadas"
        self.message_user(request, f"Horas extra {accion} en {resueltos} registro(s).", messages.SUCCESS)
        if ignorados:
            self.message_user(
                request,
                f"{ignorados} registro(s) ignorado(s): no tenían horas extra o ya estaban resueltos.",
                messages.WARNING,
            )

    @admin.action(description="Autorizar horas extra de los registros seleccionados", permissions=["autorizar"])
    def autorizar_horas_extra(self, request, queryset):
        self._resolver(request, queryset, aprobar=True)

    @admin.action(description="Rechazar horas extra de los registros seleccionados", permissions=["autorizar"])
    def rechazar_horas_extra(self, request, queryset):
        self._resolver(request, queryset, aprobar=False)


class SituacionFilter(admin.SimpleListFilter):
    """Filtro lateral por color del semáforo."""
    title = "situación"
    parameter_name = "situacion"

    def lookups(self, request, model_admin):
        return list(ETIQUETAS_SEMAFORO.items())

    def queryset(self, request, queryset):
        limite = date.today() + timedelta(days=DIAS_AVISO)
        if self.value() == "rojo":
            return queryset.filter(vence_hasta__isnull=True)
        if self.value() == "amarillo":
            return queryset.filter(vence_hasta__lte=limite)
        if self.value() == "verde":
            return queryset.filter(vence_hasta__gt=limite)
        return queryset


@admin.register(AlertaPuestoCritico)
class AlertaPuestoCriticoAdmin(admin.ModelAdmin):
    """Pantalla de ALERTAS (HU3): empleados de puestos críticos, los más urgentes primero."""
    list_display = ("apellido_nombre", "cuil", "sector_asignado", "habilitado_hasta", "situacion")
    list_filter = (SituacionFilter,)
    search_fields = ("apellido_nombre", "cuil")

    def get_queryset(self, request):
        return anotar_vencimiento_vigente(super().get_queryset(request))

    def get_ordering(self, request):
        return [F("vence_hasta").asc(nulls_first=True), "apellido_nombre"]  # rojos primero

    @admin.display(description="Habilitado hasta", ordering="vence_hasta")
    def habilitado_hasta(self, obj):
        return obj.vence_hasta or "—"

    @admin.display(description="Situación")
    def situacion(self, obj):
        return ETIQUETAS_SEMAFORO[semaforo(obj.vence_hasta)]

    def changelist_view(self, request, extra_context=None):
        resumen = resumen_puestos_criticos()
        if resumen["rojo"]:
            messages.error(request, f"{resumen['rojo']} empleado(s) en puesto crítico SIN capacitación vigente.")
        if resumen["amarillo"]:
            messages.warning(request, f"{resumen['amarillo']} empleado(s) con capacitación que vence en {DIAS_AVISO} días o menos.")
        return super().changelist_view(request, extra_context)

    # Pantalla de solo lectura: los datos se corrigen en Legajos y Capacitaciones.
    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


# --- Usuarios: los permisos se asignan solo a través de los grupos (roles) ---
admin.site.unregister(User)  # reemplazamos el administrador de usuarios por defecto


@admin.register(User)
class UsuarioAdmin(UserAdmin):
    """
    Igual al de Django, pero SIN el campo 'Permisos de usuario':
    los permisos se asignan únicamente a través de los grupos (roles).
    """
    filter_horizontal = ("groups",)

    def get_fieldsets(self, request, obj=None):
        resultado = []
        for nombre, opciones in super().get_fieldsets(request, obj):
            campos = tuple(c for c in opciones.get("fields", ()) if c != "user_permissions")
            resultado.append((nombre, {**opciones, "fields": campos}))
        return resultado
