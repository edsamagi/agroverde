# MODELO de usuarios: aquí está todo el SQL sobre la tabla `usuarios`.
# Recibe datos ya validados por el controlador y devuelve diccionarios.
import uuid

from db.conexion import consultar, ejecutar


def buscar_por_email(email: str) -> dict | None:
    # LEFT JOIN porque el administrador de la app no tiene empresa (id_tenant NULL)
    # y con un JOIN normal nunca aparecería.
    filas = consultar(
        """SELECT u.id_usuario, u.id_tenant, u.rol, u.nombres, u.apellidos,
                  u.password_hash, u.estado_activo,
                  t.nombre_empresa, t.estado_activo AS tenant_activo
           FROM usuarios u
           LEFT JOIN tenants t ON t.id_tenant = u.id_tenant
           WHERE u.email = %s""",
        (email,),
    )
    return filas[0] if filas else None


def existe_email(email: str) -> bool:
    return bool(consultar("SELECT 1 FROM usuarios WHERE email = %s", (email,)))


def crear(id_tenant: str | None, rol: str, nombres: str, apellidos: str, email: str,
          telefono: str | None, password_hash: str) -> str:
    id_usuario = str(uuid.uuid4())
    ejecutar(
        """INSERT INTO usuarios
             (id_usuario, id_tenant, rol, nombres, apellidos, telefono, email, password_hash)
           VALUES (%s, %s, %s, %s, %s, %s, %s, %s)""",
        (id_usuario, id_tenant, rol, nombres, apellidos, telefono, email, password_hash),
    )
    return id_usuario
