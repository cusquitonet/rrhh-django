"""
PANEL DE ADMINISTRACIÓN: pantallas listas para cargar y consultar datos.
Se accede en http://localhost:8000/admin
Acá se decide qué columnas se ven, qué se puede buscar y filtrar.
"""
from django.contrib import admin
from .models import LegajoEmpleado, CursoSeguridad, CapacitacionSeguridad, RegistroAsistencia


@admin.register(LegajoEmpleado)
class LegajoEmpleadoAdmin(admin.ModelAdmin):
    list_display = ("apellido_nombre", "cuil", "sector_asignado", "fecha_ingreso", "activo")
    search_fields = ("apellido_nombre", "cuil")
    list_filter = ("sector_asignado", "activo")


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


@admin.register(RegistroAsistencia)
class RegistroAsistenciaAdmin(admin.ModelAdmin):
    list_display = ("empleado", "fecha", "estado_asistencia", "hora_ingreso", "hora_egreso",
                    "horas_extra", "autorizacion_horas_extra")
    list_filter = ("estado_asistencia", "autorizacion_horas_extra", "fecha")
    search_fields = ("empleado__apellido_nombre", "empleado__cuil")
    autocomplete_fields = ("empleado",)
    date_hierarchy = "fecha"
    readonly_fields = ("fecha_modificacion",)
