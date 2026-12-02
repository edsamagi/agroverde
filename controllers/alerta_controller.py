# CONTROLADOR de alertas de próxima visita. Es una función de los agrónomos:
# el administrador de la app no tiene visitas propias.
from controllers.catalogos import DIAS_ALERTA
from controllers.utilidades import formatear_fecha
from errores import ErrorPermiso, ErrorValidacion
from models import visita_model
from sesion import Sesion


def _solo_agronomo(sesion: Sesion) -> None:
    if sesion.es_super_admin or sesion.id_tenant is None:
        raise ErrorPermiso("Las alertas son solo para agrónomos")


def listar_alertas(sesion: Sesion) -> list[dict]:
    _solo_agronomo(sesion)
    alertas = []
    for a in visita_model.alertas(DIAS_ALERTA, sesion.id_tenant, sesion.id_usuario):
        dias = a["dias"]
        alertas.append({
            "id": a["id_visita"],
            "cliente": a["cliente"],
            "finca": a["nombre_finca"],
            "cultivo": a["nombre_cultivo"],
            "recomendaciones": a["recomendaciones"] or "Ninguna",
            "fecha": formatear_fecha(a["fecha_proxima_visita"]),
            "dias": dias,
            # la regla (vencida / hoy / próxima) se decide aquí; la vista solo elige el color
            "estado": "vencida" if dias < 0 else ("hoy" if dias == 0 else "proxima"),
        })
    return alertas


def marcar_atendida(sesion: Sesion, id_visita: str) -> None:
    _solo_agronomo(sesion)
    if not visita_model.marcar_atendida(id_visita, sesion.id_tenant, sesion.id_usuario):
        raise ErrorValidacion("La visita no existe o no tienes permiso para modificarla")
