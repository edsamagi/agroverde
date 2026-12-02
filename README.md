# AgroRécord · Sistema multi-tenant de visitas agronómicas

Aplicación Flet (Python) con MySQL 8.0, organizada en Modelo-Vista-Controlador.

## Puesta en marcha

1. **Base de datos** (MySQL Workbench, conexión root): ejecutar `database/schema.sql` y luego `database/seed.sql`.
2. **Configuración**: copiar `.env.example` como `.env` y poner la clave de `agroverde_app`.
3. **Dependencias**: `pip install -r requirements.txt`
4. **Ejecutar**: `flet run main.py`

Usuarios de prueba (clave `Agro2026*`):

| Correo | Rol | Empresa |
|---|---|---|
| admin@agrorecord.com | SUPER_ADMIN (administrador de la app) | ninguna |
| ivan@agroverde.com | AGRONOMO | Agroverde |
| carlos@campoycosecha.com | AGRONOMO | Campo y Cosecha |

## Roles

| | Administrador de la app | Agrónomo |
|---|---|---|
| Pertenece a una empresa | No (`id_tenant` NULL) | Sí |
| Crea / activa / desactiva empresas | Sí | No |
| Se registra solo | No | Sí, eligiendo su empresa |
| Registra visitas y ve alertas | No | Sí |
| Historial | De todas las empresas, con filtro por empresa | Solo sus visitas |
| Editar y eliminar visitas | Cualquiera | Solo las suyas |

## Capas

| Capa | Carpeta | Responsabilidad | Lo que NO hace |
|---|---|---|---|
| Vista | `views/` | Dibujar pantallas y capturar clics | SQL, reglas de negocio |
| Controlador | `controllers/` | Validar, aplicar reglas y permisos, dar formato | SQL, widgets de Flet |
| Modelo | `models/` + `db/` | Todo el SQL parametrizado, con el filtro de empresa | Validar formularios, conocer Flet |

Dependencias: `views → controllers → models → db`. Nunca al revés.
Cada archivo de `views/` trae al inicio la ruta de sus acciones principales.

## Ruta del código: de la interfaz a la base de datos

**Iniciar sesión**
`login_view.ingresar` → `auth_controller.iniciar_sesion` → `usuario_model.buscar_por_email` → MySQL
(`usuarios` LEFT JOIN `tenants`). El controlador compara el hash y crea la `Sesion`.

**Registro de agrónomo**
- Lista de empresas: `registro_view.mostrar` → `auth_controller.empresas_para_registro` → `tenant_model.listar_activas`.
- Crear cuenta: `registro_view.crear_cuenta` → `auth_controller.registrar_agronomo` → `usuario_model.crear` (rol AGRONOMO).

**Crear una empresa (administrador)**
`empresas_view.crear` → `empresa_controller.crear` (exige rol admin, valida NIT) → `tenant_model.crear` → MySQL.

**Guardar una visita (agrónomo)**
`visita_view.guardar` → `visita_controller.registrar_visita` → `visita_model.registrar_completa`
→ MySQL (`clientes`, `fincas`, `lotes`, `visitas`, `hallazgos_visita` en una transacción).

**Editar una visita (agrónomo o administrador)**
- Abrir: `historial_view` (botón Editar) → `visita_view.mostrar(id)` → `visita_controller.obtener_para_editar` → `visita_model.obtener`.
- Guardar: `visita_view.guardar` → `visita_controller.actualizar_visita` → `visita_model.actualizar_completa`.

**Historial y filtro por empresa**
`historial_view.mostrar` → `visita_controller.listar_historial` → `visita_model.listar`
→ vista SQL `v_visitas_detalle`. El filtro por empresa solo se acepta si la sesión es del administrador.

**Eliminar una visita**
`historial_view.eliminar` → `visita_controller.eliminar_visita` → `visita_model.eliminar`.

**Alertas (agrónomo)**
`alertas_view.mostrar` → `alerta_controller.listar_alertas` → `visita_model.alertas`.
Marcar como visitado: `alerta_controller.marcar_atendida` → `visita_model.marcar_atendida`.

## Aislamiento entre empresas

MySQL no tiene RLS (eso es de PostgreSQL), así que el aislamiento se aplica en el Modelo:

- Cada tabla de negocio tiene `id_tenant` (o lo hereda de su tabla padre: `lotes` por `fincas`).
- Cada función de `models/visita_model.py` arma su `WHERE` con `_filtros(id_tenant, id_agronomo)`.
- El `id_tenant` sale de la `Sesion` creada en el login, nunca de un campo del formulario.
- `None` en esos filtros significa "sin límite" y solo lo envía el controlador cuando la sesión es la del
  administrador de la app. Si un agrónomo llegara sin empresa, el login lo rechaza y `_alcance()` también.
- La regla "solo el administrador no tiene empresa" la hace cumplir el controlador: MySQL no permite
  un `CHECK` sobre una columna que es llave foránea.

## Seguridad aplicada

- Contraseñas con hash PBKDF2-SHA256 (nunca en texto plano).
- Consultas parametrizadas (`%s`): sin inyección SQL.
- Usuario de la app con mínimo privilegio (`agroverde_app`: solo SELECT/INSERT/UPDATE/DELETE, sin DROP).
- Secretos en `.env`, fuera del código y de Git.
- Mismo mensaje de error si falla el correo o la clave.
- Los permisos se revisan en el controlador, no solo escondiendo botones en la vista.

## Pruebas

`pip install pytest` y luego `pytest tests`. Prueban los controladores con el modelo simulado
(roles, alcance por empresa, validaciones); no necesitan MySQL.
