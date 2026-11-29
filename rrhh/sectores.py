"""
SECTORES de la empresa y cuáles son PUESTOS CRÍTICOS.

Un puesto crítico es el de un sector donde se manipula plomo, ácido o maquinaria
de riesgo: ahí NO se puede operar sin una capacitación de seguridad vigente (HU3).

Si la empresa agrega un sector o cambia cuáles son críticos, se modifica ESTE archivo.
"""
from django.db import models


class Sector(models.TextChoices):
    # --- Sectores de puestos críticos ---
    MOLIENDA = "molienda", "Molienda"
    FUNDICION = "fundicion", "Fundición"
    REFINO = "refino", "Refino"
    LOGISTICA = "logistica", "Logística"
    MANTENIMIENTO = "mantenimiento", "Mantenimiento"
    # --- Otros sectores (del organigrama de la Parte III) ---
    CONTROL_CALIDAD = "control_calidad", "Control de Calidad"
    SEGURIDAD_HIGIENE = "seguridad_higiene", "Seguridad e Higiene"
    COMERCIALIZACION = "comercializacion", "Comercialización y Ventas"
    ENSAMBLADO_ELECTRIC = "ensamblado_electric", "Ensamblado de Vehículos Eléctricos"
    POST_VENTA = "post_venta", "Servicio Post Venta"
    REPUESTOS = "repuestos", "Venta de Repuestos"
    FINANZAS = "finanzas", "Finanzas"
    RECURSOS_HUMANOS = "recursos_humanos", "Recursos Humanos"
    SISTEMAS = "sistemas", "Sistemas y Tecnología"
    OTRO = "otro", "Otro"


# Valores (lo que se guarda en la base) de los sectores con puestos críticos.
SECTORES_CRITICOS = (
    Sector.MOLIENDA.value,
    Sector.FUNDICION.value,
    Sector.REFINO.value,
    Sector.LOGISTICA.value,
    Sector.MANTENIMIENTO.value,
)
