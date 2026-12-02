# CONTROLADOR de empresas. Solo el administrador de la app puede entrar aquí.
from controllers.utilidades import texto_o_none
from errores import ErrorPermiso, ErrorValidacion
from models import tenant_model
from sesion import Sesion


def _exigir_admin(sesion: Sesion) -> None:
    # La vista ya esconde el botón a los agrónomos, pero el permiso se revisa también aquí
    if not sesion.es_super_admin:
        raise ErrorPermiso("Solo el administrador de la app puede gestionar empresas")


def listar(sesion: Sesion) -> list[dict]:
    _exigir_admin(sesion)
    return [
        {"id": e["id_tenant"], "nombre": e["nombre_empresa"], "nit": e["nit_rut"],
         "telefono": e["telefono_contacto"] or "—", "activa": bool(e["estado_activo"])}
        for e in tenant_model.listar()
    ]


def crear(sesion: Sesion, datos: dict) -> None:
    _exigir_admin(sesion)
    nombre = (datos.get("nombre") or "").strip()
    nit = (datos.get("nit") or "").strip()
    telefono = "".join(c for c in (datos.get("telefono") or "") if c.isdigit()) or None

    if not nombre or not nit:
        raise ErrorValidacion("El nombre y el NIT son obligatorios")
    if len(nombre) > 150 or len(nit) > 20:
        raise ErrorValidacion("El nombre o el NIT son demasiado largos")
    if tenant_model.existe_nit(nit):
        raise ErrorValidacion("Ya existe una empresa con ese NIT")
    tenant_model.crear(nombre, nit, texto_o_none(telefono))


def cambiar_estado(sesion: Sesion, id_tenant: str, activa: bool) -> None:
    _exigir_admin(sesion)
    if not tenant_model.cambiar_estado(id_tenant, activa):
        raise ErrorValidacion("La empresa no existe")
