"""
ROLES = qué puede hacer cada tipo de usuario.
Corresponden a las lanes (carriles) del BPMN de la Parte IV.

Django da 4 permisos por tabla: add (agregar), change (modificar),
delete (borrar) y view (solo ver). Acá se define cuáles recibe cada rol.

Si cambia quién puede hacer qué, se modifica ESTE archivo y se vuelve a
ejecutar:  python manage.py crear_roles
"""

# Atajos para escribir los permisos de forma legible
VER = ["view"]
VER_Y_EDITAR = ["view", "add", "change"]
TODO = ["view", "add", "change", "delete"]

# rol -> { tabla (nombre del modelo en minúscula): [permisos] }
ROLES = {
    # Analista de RR.HH. (HU1): administra los legajos y consulta el resto.
    "Recursos Humanos": {
        "legajoempleado": TODO,
        "cursoseguridad": VER,
        "capacitacionseguridad": VER,
        "registroasistencia": VER,
        "alertapuestocritico": VER,
    },
    # Jefe de planta (HU2): carga asistencia y horas extra de su personal.
    "Jefe de planta": {
        "legajoempleado": VER,
        "registroasistencia": VER_Y_EDITAR + ["autorizar"],  # solo el jefe autoriza horas extra
        "capacitacionseguridad": VER,
        "alertapuestocritico": VER,
    },
    # Seguridad e Higiene (HU3): gestiona cursos y capacitaciones.
    "Seguridad e Higiene": {
        "legajoempleado": VER,
        "cursoseguridad": TODO,
        "capacitacionseguridad": TODO,
        "alertapuestocritico": VER,
    },
    # Finanzas / Liquidación: solo consulta para liquidar haberes.
    "Finanzas": {
        "legajoempleado": VER,
        "registroasistencia": VER,
    },
    # Operario: no usa el panel de administración. Cuando existan las pantallas
    # de fichaje (etapa 5) se le dará acceso solo a fichar su propio ingreso/egreso.
    "Operario": {},
}
