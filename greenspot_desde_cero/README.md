# GreenSpot · Sistema de recepción y control de producción

**Proyecto educativo, versión inicial creada desde cero a partir del Informe 2 de la EV2.**

Este proyecto **no es un producto aprobado por la empresa ni un despliegue real**. Incluye pantallas, modelos, lógica de negocio, controles básicos, exportación Excel y pruebas automatizadas. En Windows se puede comenzar con SQLite para facilitar el aprendizaje, y migrar posteriormente a PostgreSQL. MongoDB queda disponible como destino de eventos del outbox.

## Qué incluye

- Login usando autenticación de Django, y grupos de permiso: `Operario`, `Jefatura`, `TI`.
- Alta de recepciones/lotes: proveedor, material, fecha, turno y pesaje inicial.
- Catálogos de `Material`, `Proveedor`, `Turno` y `Maquina`.
- Trazabilidad HDPE/LDPE: recepción → triturado → extrusión.
- Trazabilidad EPS (simplificada): recepción → 9 bloques → compactado. **El número y las reglas exactas requieren validación con GreenSpot**.
- Cálculo de merma en kg y porcentaje: `(peso inicial - último peso) / peso inicial * 100`.
- Prevención de pesos negativos, etapas fuera de orden y repeticiones de etapa.
- Correcciones auditadas de jefatura/TI para pesajes y bloques EPS, con motivo y valores anterior/nuevo.
- Exportación XLSX usando openpyxl. **No reproduce todavía la planilla exacta de GreenSpot porque no se adjuntó el modelo original**.
- QR por lote que lleva a su página de trazabilidad, y un QR fijo de planta que abre la selección de lotes abiertos para registrar pesajes tras iniciar sesión.
- Pantalla de escaneo con `BarcodeDetector` cuando el navegador es compatible (alternativa manual incluida).
- `EventoPendiente` (outbox) para persistir auditoría en SQL y sincronizar a MongoDB sin perder eventos ante caídas temporales.
- Pruebas automatizadas en `core/tests.py`.

## Instalación Windows PowerShell (ruta más simple)

Instala **Python 3.11 o posterior**, Git opcional, y abre la terminal en esta carpeta.

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe manage.py makemigrations core
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py seed_demo --password "TuClaveDeDemostracion2026!"
.\.venv\Scripts\python.exe manage.py runserver
```

Abre http://127.0.0.1:8000 e inicia sesión con `operario_demo` o `jefatura_demo` y la contraseña que elegiste.

**No hace falta ejecutar `Activate.ps1`**: los comandos usan directamente el ejecutable del entorno virtual, evitando problemas con políticas de ejecución de PowerShell.

### Para usar el panel de Django Admin

```powershell
.\.venv\Scripts\python.exe manage.py createsuperuser
```

Accede a http://127.0.0.1:8000/admin/ con esa cuenta, donde puedes mantener catálogos. No uses información real de la empresa en este entorno de demostración.

## Secuencia recomendada para primera demo

1. Inicia sesión como `operario_demo`.
2. Nueva recepción → `LOTE-001` → HDPE → proveedor de demostración → turno → 1000 kg.
3. Abre el lote y registra 910 kg en Triturado.
4. Registra 820 kg en Extrusión: debe mostrar 180 kg y 18 % de merma.
5. Cierra sesión, entra como `jefatura_demo` y exporta el Excel.
6. Corrige el pesaje de 910 a 900 kg, indicando un motivo mínimo de 10 caracteres.
7. Abre el detalle y consulta los movimientos. La auditoría aparece en el panel de administración o en la base de datos.

## Ejecutar pruebas automatizadas

```powershell
.\.venv\Scripts\python.exe manage.py test
```

Las pruebas usan una base temporal creada por Django. Ejecuta el comando en el entorno que quieras validar y guarda la salida junto con la fecha, versión y resultados.

## Desplegar en Render con Supabase

El repositorio incluye `render.yaml` en la raíz y configura el servicio para usar PostgreSQL gestionado por Supabase.

1. Crea un proyecto PostgreSQL en Supabase y copia su cadena de conexión **Shared Pooler, Session mode**. Render puede no alcanzar el host de conexión directa IPv6 de Supabase; usa la cadena del pooler con SSL.
2. En Render crea un Blueprint desde este repositorio. El directorio raíz de la aplicación es `greenspot_desde_cero`. Al sincronizar el Blueprint, ingresa la cadena de conexión de Supabase cuando se solicite `DATABASE_URL`.
3. Render genera `DJANGO_SECRET_KEY` y configura `DJANGO_DEBUG=0`. El host `onrender.com` se agrega automáticamente a `ALLOWED_HOSTS` y a `CSRF_TRUSTED_ORIGINS`. Para un dominio propio, agrega también ese host a `DJANGO_ALLOWED_HOSTS` y su origen HTTPS a `CSRF_TRUSTED_ORIGINS`.
4. El despliegue ejecuta `collectstatic` y aplica las migraciones antes de iniciar Gunicorn. El Blueprint ejecuta las migraciones al arrancar para simplificar este prototipo de una instancia; antes de escalar, muévelas a un paso de despliegue único. Crea el usuario administrador desde un entorno conectado a esa base y asigna los grupos de acceso necesarios.
5. Una base Supabase nueva no incluye los datos de `db.sqlite3`; las migraciones crean el esquema, pero la importación de datos locales es un paso separado. No uses las cuentas de demostración en producción.
6. Imprime un QR nuevo desde el dominio HTTPS de Render; no reutilices el QR con la dirección local.

Guarda `DATABASE_URL` y cualquier otra credencial únicamente en variables de entorno secretas. No las agregues a Git ni las compartas en mensajes.

## Usar PostgreSQL + MongoDB localmente (opcional)

La base por defecto es SQLite para aprender. Para usar PostgreSQL:

1. Instala Docker Desktop o PostgreSQL directamente. Para Docker, configura variables `POSTGRES_PASSWORD` en el entorno y ejecuta `docker compose up -d`.
2. Define `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_HOST` y `POSTGRES_PORT` en PowerShell o en tu entorno de desarrollo. **El archivo `.env` de ejemplo no se carga automáticamente**; debes configurar las variables o usar un gestor de variables.
3. Ejecuta `manage.py migrate` de nuevo en la base PostgreSQL vacía.
4. Para MongoDB define `MONGO_URI=mongodb://localhost:27017` y ejecuta `python manage.py sincronizar_auditoria`; programa este comando periódicamente en un entorno de operación real.

**Importante:** las migraciones son sobre una base vacía; no asumas que los datos de SQLite se copian solos a PostgreSQL.

## Limitaciones, verificaciones y decisiones pendientes

- Este trabajo aún requiere pruebas reales de integración y aceptación con operarios/jefatura, pruebas de rendimiento, instalación en infraestructura autorizada, plan de recuperación y documentación de evidencias.
- Seguridad pendiente para despliegue: rate-limiting de login, política de expiración de sesión acordada, HTTPS y proxy Nginx, políticas de respaldo, monitoreo, revisión de roles, revisión de dependencias y autenticación reforzada para cuentas privilegiadas.
- El cálculo de merma no sustituye la regla oficial para estimaciones de pellets a partir de promedios históricos; se necesita la tabla real de GreenSpot.
- El sistema usa **un pesaje por etapa por lote** como simplificación. Si la empresa realiza pesajes múltiples por etapa o movimientos de inventario, se debe actualizar el modelo.
- La corrección de un pallet EPS completado requiere una operación específica de corrección de bloques, aún no implementada.
- No se dispone del Excel original aprobado por jefatura ni de un acta que confirme la regla de nueve bloques.
- El QR contiene una URL de acceso al sistema; su lectura no concede permisos sin autenticación. Para abrirlo desde otro dispositivo, inicia el servidor con una IP LAN accesible y configura `DJANGO_ALLOWED_HOSTS`. Si usas la cámara integrada en la web, necesita HTTPS o localhost y un navegador compatible. No envíes credenciales por HTTP en redes no confiables.
- El QR fijo de planta se puede abrir para imprimir desde la página de lotes. Imprímelo usando la URL HTTPS o el host de red al que tendrán acceso los celulares; el código no almacena credenciales ni identifica un lote.
- Los usuarios `*_demo` no deben utilizarse en ambientes productivos.

## Organización de carpetas

```text
greenspot/
├── manage.py                 # ejecución de Django
├── greenspot/                # configuración y rutas globales
├── core/
│   ├── models.py             # tablas y relaciones
│   ├── forms.py              # formularios
│   ├── services/
│   │   ├── production.py     # recepción, pesajes y flujo de producción
│   │   └── audit.py          # correcciones auditables
│   ├── views/
│   │   ├── production.py     # pantallas y acciones de producción
│   │   ├── audit.py          # correcciones
│   │   ├── reports.py        # exportación Excel
│   │   ├── qr.py             # generación y escaneo QR
│   │   └── common.py         # permisos compartidos
│   ├── urls.py               # rutas
│   ├── admin.py              # mantenimiento administrativo
│   ├── tests.py              # pruebas automatizadas
│   ├── management/commands/  # datos demo y sincronización Mongo
│   ├── templates/            # HTML
│   └── static/               # CSS y JS
├── docs/                     # relación con la rúbrica y matriz de pruebas
├── requirements.txt          # librerías
└── docker-compose.yml        # bases PostgreSQL y MongoDB (opcional)
```
