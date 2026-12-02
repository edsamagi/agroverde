# MODELO de empresas (tenants). Solo el administrador de la app las crea y las activa/desactiva.
import uuid

from db.conexion import consultar, ejecutar


def listar() -> list[dict]:
    return consultar(
        """SELECT id_tenant, nombre_empresa, nit_rut, telefono_contacto, estado_activo
           FROM tenants
           ORDER BY nombre_empresa"""
    )


def listar_activas() -> list[dict]:
    # La usa el registro del agrónomo para llenar la lista de empresas.
    return consultar(
        """SELECT id_tenant, nombre_empresa
           FROM tenants
           WHERE estado_activo = 1
           ORDER BY nombre_empresa"""
    )


def buscar_activa(id_tenant: str) -> dict | None:
    filas = consultar(
        "SELECT id_tenant, nombre_empresa FROM tenants WHERE id_tenant = %s AND estado_activo = 1",
        (id_tenant,),
    )
    return filas[0] if filas else None


def existe_nit(nit: str) -> bool:
    return bool(consultar("SELECT 1 FROM tenants WHERE nit_rut = %s", (nit,)))


def crear(nombre: str, nit: str, telefono: str | None) -> str:
    id_tenant = str(uuid.uuid4())
    ejecutar(
        """INSERT INTO tenants (id_tenant, nombre_empresa, nit_rut, telefono_contacto)
           VALUES (%s, %s, %s, %s)""",
        (id_tenant, nombre, nit, telefono),
    )
    return id_tenant


def cambiar_estado(id_tenant: str, activa: bool) -> bool:
    return ejecutar(
        "UPDATE tenants SET estado_activo = %s WHERE id_tenant = %s",
        (1 if activa else 0, id_tenant),
    ) > 0
