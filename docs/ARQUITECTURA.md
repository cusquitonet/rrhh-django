# Arquitectura: dónde tocar cada cosa

| Quiero...                                         | Archivo                  |
|---------------------------------------------------|--------------------------|
| Agregar o cambiar un campo de una tabla           | `rrhh/models.py` (+ makemigrations y migrate) |
| Cambiar qué columnas/filtros se ven en el admin   | `rrhh/admin.py`          |
| Cambiar una regla de negocio (vigencia, horas)    | `rrhh/services.py`       |
| Agregar pantallas propias (futuro)                | `rrhh/views.py`, `rrhh/templates/`, `config/urls.py` |
| Cambiar base de datos, idioma, zona horaria       | `config/settings.py` y `.env` |
| Agregar un sector o cambiar cuáles son críticos   | `rrhh/sectores.py`       |
| Cambiar cómo se valida un dato (ej. CUIL)         | `rrhh/validators.py`     |
| Cambiar qué puede hacer cada rol                  | `rrhh/roles.py` (+ `python manage.py crear_roles`) |
| Probar que una regla funciona                     | `rrhh/tests/`            |

## Flujo de una petición
Navegador -> `config/urls.py` -> vista (admin o propia) -> `services.py` (reglas) -> `models.py` -> PostgreSQL.

## Correspondencia con el TP
| Diccionario de datos / BPMN              | Código                              |
|------------------------------------------|-------------------------------------|
| LEGAJO_EMPLEADO                          | `LegajoEmpleado`                    |
| REGISTRO_ASISTENCIA                      | `RegistroAsistencia`                |
| CURSO_SEGURIDAD                          | `CursoSeguridad`                    |
| CAPACITACION_SEGURIDAD                   | `CapacitacionSeguridad`             |
| Compuerta «¿Capacitación vigente?»       | `services.capacitacion_vigente()`   |
| Compuerta «¿Legajo válido?»              | `services.validar_legajo()`         |
| Compuerta «¿Capacitación vigente?» + semáforo | `services.semaforo()`, `situacion_empleado()` |
| Indicador 4 (% habilitados en puestos críticos) | `services.resumen_puestos_criticos()` o `python manage.py indicador_puestos_criticos` |
| Semáforo indicador 4 (listas)                     | `capacitaciones_por_vencer()` / `capacitaciones_vencidas()` |

## Diferencias deliberadas con el diccionario
- `LegajoEmpleado.activo`: necesario para migrar "legajos activos" (indicador 2).
- `hora_ingreso`, `hora_egreso`, `autorizacion_horas_extra`, `fecha_modificacion`: figuran como ampliación futura en la Parte III, pero el BPMN y los indicadores 5 y 7 los necesitan.
- Restricción de unicidad (empleado, fecha) en asistencia: evita duplicar el fichaje del mismo día.

## Roles (lanes del BPMN)
| Rol                  | Qué puede hacer en el panel                                   |
|----------------------|---------------------------------------------------------------|
| Recursos Humanos     | Alta, baja y modificación de legajos; consulta el resto       |
| Jefe de planta       | Carga y modifica asistencia y horas extra; consulta legajos y capacitaciones |
| Seguridad e Higiene  | Gestiona cursos y capacitaciones; consulta legajos            |
| Finanzas             | Solo consulta legajos y asistencia                            |
| Operario             | Sin acceso al panel (usará pantallas de fichaje más adelante) |

Para que un usuario entre al panel admin necesita **"Es staff"** tildado y pertenecer a un grupo.

## Puestos críticos (HU3)
Sectores críticos: Molienda, Fundición, Refino, Logística y Mantenimiento (`rrhh/sectores.py`).
- **Semáforo:** rojo = sin capacitación aprobada y vigente; amarillo = vence en 30 días o menos; verde = en regla.
- **Restricción de asignación:** un empleado existente no puede pasar a un sector crítico sin capacitación vigente (`LegajoEmpleado.clean`).
- **Legajo nuevo:** puede crearse directamente en un sector crítico (no podría tener capacitación antes de existir), pero queda en rojo y el panel muestra una advertencia.
- **Fichaje:** según el BPMN, la asistencia se registra igual; lo que se bloquea es la asignación al puesto y se genera la alerta.
- **Pantalla de alertas:** *Alertas de puestos críticos* en el panel (solo lectura, rojos primero).
