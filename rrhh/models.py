"""
MODELOS = las tablas de la base de datos.
Cada clase es una tabla y cada atributo es una columna.
Reflejan el Diccionario de Datos de la Parte III del TP.

Si necesitás agregar o cambiar un campo:
  1. Editá la clase acá.
  2. python manage.py makemigrations
  3. python manage.py migrate
"""
from django.core.exceptions import ValidationError
from django.db import models

from .sectores import Sector, SECTORES_CRITICOS
from .validators import validar_cuil


class LegajoEmpleado(models.Model):
    """Entidad LEGAJO_EMPLEADO (HU1)."""

    id_empleado = models.AutoField(primary_key=True)
    apellido_nombre = models.CharField("Apellido y nombre", max_length=150)
    cuil = models.CharField(
        "CUIL",
        max_length=11,
        unique=True,  # no pueden existir dos legajos con el mismo CUIL
        validators=[validar_cuil],  # formato + dígito verificador (ver rrhh/validators.py)
    )
    fecha_ingreso = models.DateField("Fecha de ingreso")
    sector_asignado = models.CharField("Sector asignado", max_length=100, choices=Sector.choices)
    # Campo agregado respecto del diccionario: permite migrar "legajos activos" (indicador 2)
    # y dar de baja a alguien sin borrar su historial.
    activo = models.BooleanField("Activo", default=True)

    class Meta:
        verbose_name = "legajo"
        verbose_name_plural = "legajos"
        ordering = ["apellido_nombre"]

    def clean(self):
        """
        Regla HU3: no se puede ASIGNAR a un empleado existente a un sector de puesto
        crítico si no tiene una capacitación de seguridad vigente.
        (Un legajo nuevo sí puede crearse; queda en rojo en las alertas hasta capacitarse.)
        """
        from .services import capacitacion_vigente  # import local: evita importación circular

        if self.pk and self.sector_asignado in SECTORES_CRITICOS:
            sector_anterior = (
                LegajoEmpleado.objects.filter(pk=self.pk)
                .values_list("sector_asignado", flat=True).first()
            )
            if sector_anterior != self.sector_asignado and not capacitacion_vigente(self):
                raise ValidationError({
                    "sector_asignado": "No se puede asignar a un puesto crítico sin una "
                                       "capacitación de seguridad aprobada y vigente."
                })

    def __str__(self):
        return f"{self.apellido_nombre} ({self.cuil})"


class CursoSeguridad(models.Model):
    """Entidad CURSO_SEGURIDAD: catálogo de cursos (se carga una sola vez cada curso)."""

    id_curso = models.AutoField(primary_key=True)
    nombre_curso = models.CharField("Nombre del curso", max_length=200, unique=True)

    class Meta:
        verbose_name = "curso de seguridad"
        verbose_name_plural = "cursos de seguridad"
        ordering = ["nombre_curso"]

    def __str__(self):
        return self.nombre_curso


class CapacitacionSeguridad(models.Model):
    """Entidad CAPACITACION_SEGURIDAD: asignación de un curso a un empleado (HU3)."""

    id_capacitacion = models.AutoField(primary_key=True)
    curso = models.ForeignKey(
        CursoSeguridad, on_delete=models.PROTECT, db_column="id_curso",
        related_name="capacitaciones", verbose_name="Curso",
    )
    empleado = models.ForeignKey(
        LegajoEmpleado, on_delete=models.PROTECT, db_column="id_empleado",
        related_name="capacitaciones", verbose_name="Empleado",
    )
    fecha_realizacion = models.DateField("Fecha de realización")
    fecha_vencimiento = models.DateField("Fecha de vencimiento")
    estado_aprobacion = models.BooleanField("Aprobada", default=False)

    class Meta:
        verbose_name = "capacitación de seguridad"
        verbose_name_plural = "capacitaciones de seguridad"
        ordering = ["fecha_vencimiento"]
        indexes = [models.Index(fields=["empleado", "fecha_vencimiento"])]

    def clean(self):
        # Regla de negocio simple: el vencimiento no puede ser anterior a la realización.
        if self.fecha_realizacion and self.fecha_vencimiento:
            if self.fecha_vencimiento < self.fecha_realizacion:
                raise ValidationError("El vencimiento no puede ser anterior a la fecha de realización.")

    def __str__(self):
        return f"{self.empleado} - {self.curso}"


class RegistroAsistencia(models.Model):
    """Entidad REGISTRO_ASISTENCIA: un registro por empleado por día (HU2)."""

    class Estado(models.TextChoices):
        PRESENTE = "presente", "Presente"
        TARDE = "tarde", "Tarde"
        AUSENTE_JUSTIFICADO = "ausente_justificado", "Ausente justificado"
        AUSENTE_INJUSTIFICADO = "ausente_injustificado", "Ausente injustificado"

    id_asistencia = models.AutoField(primary_key=True)
    empleado = models.ForeignKey(
        LegajoEmpleado, on_delete=models.PROTECT, db_column="id_empleado",
        related_name="asistencias", verbose_name="Empleado",
    )
    fecha = models.DateField("Fecha")
    estado_asistencia = models.CharField(
        "Estado", max_length=30, choices=Estado.choices, default=Estado.PRESENTE
    )
    # En el TP figuran como "ampliación futura", pero el BPMN ya modela el fichaje
    # de ingreso y egreso, así que se incluyen desde el inicio.
    hora_ingreso = models.TimeField("Hora de ingreso", null=True, blank=True)
    hora_egreso = models.TimeField("Hora de egreso", null=True, blank=True)
    horas_extra = models.PositiveIntegerField("Horas extra", default=0)
    # Ampliaciones previstas en la Parte III (indicadores 5 y 7).
    # None = pendiente de decisión, True = autorizadas, False = rechazadas.
    autorizacion_horas_extra = models.BooleanField("Horas extra autorizadas", null=True, blank=True)
    fecha_modificacion = models.DateTimeField("Última modificación", auto_now=True)

    class Meta:
        verbose_name = "registro de asistencia"
        verbose_name_plural = "registros de asistencia"
        ordering = ["-fecha"]
        constraints = [
            models.UniqueConstraint(fields=["empleado", "fecha"], name="una_asistencia_por_empleado_y_dia"),
        ]
        # Índice pensado para el reporte mensual (meta de 3 segundos).
        indexes = [models.Index(fields=["empleado", "fecha"])]

    def __str__(self):
        return f"{self.empleado} - {self.fecha}"


class AlertaPuestoCritico(LegajoEmpleado):
    """
    Modelo "proxy": no crea una tabla nueva, es otra VISTA de LegajoEmpleado.
    Sirve para tener en el panel una pantalla propia de alertas (ver admin.py).
    """

    class Meta:
        proxy = True
        verbose_name = "alerta de puesto crítico"
        verbose_name_plural = "alertas de puestos críticos"
