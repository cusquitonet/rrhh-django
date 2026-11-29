# Sistema de Gestión de RR.HH. — Baterías Elpra S.A.

Código del sistema descripto en el TP Integrador (Organización Empresarial, UTN, Grupo 15).
Documentación del proyecto: https://github.com/cusquitonet/elpra-rrhh-documentacion

**Stack:** Python · Django 5.2 · PostgreSQL 16 (en Docker).

## Puesta en marcha paso a paso

### Paso 0 — Requisitos
Python 3.11+, Git y Docker Desktop instalados.

### Paso 1 — Entorno virtual y dependencias
```bash
python -m venv .venv
# Windows:     .venv\Scripts\activate
# Linux / Mac: source .venv/bin/activate
pip install -r requirements.txt
```

### Paso 2 — Configuración
Copiá `env.ejemplo` (o `.env.example`, es el mismo contenido; este último puede estar oculto en tu explorador) y llamá a la copia `.env`, con el punto adelante, en la raíz del proyecto. Los valores ya coinciden con `docker-compose.yml`.
```bash
# Windows (cmd):  copy env.ejemplo .env
# Linux / Mac:    cp env.ejemplo .env
```
Cambiá `DJANGO_SECRET_KEY` por una clave propia.

### Paso 3 — Base de datos PostgreSQL
```bash
docker compose up -d
```
Verificá con `docker compose ps` que `elpra_db` esté "running".

### Paso 4 — Crear las tablas
```bash
python manage.py makemigrations rrhh   # genera el "plano" de las tablas desde models.py
python manage.py migrate               # crea las tablas en PostgreSQL
```
Subí a Git la carpeta `rrhh/migrations/` que se genera.

### Paso 5 — Usuario administrador
```bash
python manage.py createsuperuser
```

### Paso 6 — Ejecutar
```bash
python manage.py runserver
```
Abrí http://localhost:8000/admin, ingresá y cargá un curso, un legajo y una capacitación.

### Paso 7 — Crear los roles
```bash
python manage.py crear_roles
```
Luego, en el admin, creá un usuario por rol (Usuarios -> Añadir), tildá **"Es staff"** y asignale su grupo.

### Paso 8 — Pruebas automáticas
```bash
python manage.py test
```

## Cómo se organiza el código
Ver [`docs/ARQUITECTURA.md`](docs/ARQUITECTURA.md).

## Hoja de ruta
- [x] Etapa 1: estructura, modelos, panel admin, reglas de vigencia (HU3 base)
- [x] Etapa 2: roles y grupos de permisos (Operario, Jefe de planta, RR.HH., Seguridad e Higiene, Finanzas)
- [x] Etapa 3: HU1, validación de legajo y CUIL
- [ ] Etapa 4: HU3, bloqueo de puestos críticos y alertas
- [ ] Etapa 5: HU2, asistencia, cálculo y autorización de horas extra
- [ ] Etapa 6: reporte mensual (≤ 3 s con 500 colaboradores) y exportación
- [ ] Etapa 7: importador desde Excel
- [ ] Etapa 8: Docker de la app y acceso remoto (Tailscale Serve)

## Flujo de trabajo en Git
Ramas por funcionalidad (`feat/...`), commits `tipo: descripción` y Pull Request revisado por el otro integrante, igual que en el repo de documentación.
