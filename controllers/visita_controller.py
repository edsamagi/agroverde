# CONTROLADOR de visitas: valida el formulario, decide las reglas y llama al modelo.
#
# Reglas de esta capa:
#   - el agrónomo solo ve, edita y borra SUS visitas (de su empresa)
#   - el administrador de la app ve y edita las de cualquier empresa, pero no registra visitas
#   - la visita queda PROGRAMADA si la fecha es futura, y COMPLETADA si no
#   - la próxima visita no puede ser anterior a la visita
import datetime
from decimal import Decimal

from controllers import catalogos
from controllers.utilidades import (a_fecha, formatear_fecha, formatear_moneda,
                                    parsear_area, parsear_costo, texto_o_none)
from errores import ErrorPermiso, ErrorValidacion
from models import visita_model
from sesion import Sesion


def _alcance(sesion: Sesion):
    """Devuelve (id_tenant, id_agronomo) con los que se limitan las consultas del modelo.
    None = sin límite, y eso solo le toca al administrador de la app."""
    if sesion.es_super_admin:
        return None, None
    if sesion.id_tenant is None:
        # no debería pasar (el login lo impide), pero si pasa preferimos fallar a mostrar todo
        raise ErrorPermiso("Tu usuario no tiene empresa asignada")
    return sesion.id_tenant, sesion.id_usuario


# ------------------------------------------------------------ validación común
def _validar(datos: dict) -> dict:
    """Revisa el formulario (sirve para registrar y para editar) y arma el diccionario
    que recibe el modelo."""
    cliente = (datos.get("cliente") or "").strip()
    if not cliente:
        raise ErrorValidacion("Escribe el nombre del cliente")
    if len(cliente) > 150:
        raise ErrorValidacion("El nombre del cliente es demasiado largo")

    telefono = "".join(c for c in (datos.get("telefono") or "") if c.isdigit()) or None
    if telefono and len(telefono) > 20:
        raise ErrorValidacion("El teléfono es demasiado largo")

    cultivo = (datos.get("cultivo") or "").strip()
    if cultivo == catalogos.OPCION_OTRO_CULTIVO:
        cultivo = (datos.get("cultivo_otro") or "").strip()
    if not cultivo:
        raise ErrorValidacion("Selecciona el cultivo")
    if len(cultivo) > 50:
        raise ErrorValidacion("El nombre del cultivo es demasiado largo")

    fecha = a_fecha(datos.get("fecha_visita"))
    if fecha is None:
        raise ErrorValidacion("Selecciona la fecha de la visita")
    proxima = a_fecha(datos.get("proxima_visita"))
    if proxima is not None and proxima < fecha:
        raise ErrorValidacion("La próxima visita no puede ser anterior a la visita")

    hoy = datetime.date.today()
    # la columna es DATETIME: si es hoy usamos la hora actual, si no, las 8 am
    hora = datetime.datetime.now().time().replace(microsecond=0) if fecha == hoy else datetime.time(8, 0)

    return {
        "cliente": cliente,
        "telefono": telefono,
        "finca": (datos.get("finca") or "").strip()[:100] or "Finca principal",
        "zona": texto_o_none((datos.get("zona") or "")[:100]),
        "cultivo": cultivo,
        "variedad": texto_o_none((datos.get("variedad") or "")[:50]),
        "area": parsear_area(datos.get("area")),
        "fecha_visita": datetime.datetime.combine(fecha, hora),
        "estado": "PROGRAMADA" if fecha > hoy else "COMPLETADA",
        "observaciones": texto_o_none(datos.get("observaciones")),
        "costo": parsear_costo(datos.get("costo")),
        "proxima_visita": proxima,
        "hallazgos": _validar_hallazgos(datos.get("hallazgos") or []),
    }


def _validar_hallazgos(filas: list[dict]) -> list[dict]:
    resultado = []
    for i, f in enumerate(filas, start=1):
        nombre = texto_o_none(f.get("nombre"))
        otro = texto_o_none(f.get("otro"))
        if not nombre and not otro:
            continue  # fila en blanco, se ignora
        if nombre and otro:
            raise ErrorValidacion(f"Hallazgo {i}: elige uno de la lista o escribe otro, no ambos")
        if nombre:
            if nombre not in catalogos.CATALOGO_HALLAZGOS:
                raise ErrorValidacion(f"Hallazgo {i}: opción no válida")
            tipo = catalogos.CATALOGO_HALLAZGOS[nombre]  # el tipo sale del catálogo
        else:
            nombre = otro
            tipo = f.get("tipo")  # si lo escribió a mano, tiene que decir qué es
            if tipo not in catalogos.TIPOS_HALLAZGO:
                raise ErrorValidacion(f"Hallazgo {i}: indica si '{otro}' es plaga, enfermedad o deficiencia")
        if len(nombre) > 100:
            raise ErrorValidacion(f"Hallazgo {i}: el nombre es demasiado largo")
        severidad = f.get("severidad") or "MEDIO"
        if severidad not in catalogos.SEVERIDADES:
            raise ErrorValidacion(f"Hallazgo {i}: severidad no válida")
        resultado.append({"nombre": nombre, "tipo": tipo, "severidad": severidad,
                          "recomendacion": texto_o_none(f.get("recomendacion"))})
    return resultado


# --------------------------------------------------------------- registrar
def registrar_visita(sesion: Sesion, datos: dict) -> None:
    if sesion.es_super_admin:
        raise ErrorPermiso("El administrador de la app no registra visitas")
    d = _validar(datos)
    # empresa y agrónomo salen de la sesión, no del formulario
    visita_model.registrar_completa(sesion.id_tenant, sesion.id_usuario, d)


# ------------------------------------------------------------------ editar
def obtener_para_editar(sesion: Sesion, id_visita: str) -> dict:
    """Devuelve la visita lista para llenar el formulario de edición."""
    id_tenant, id_agronomo = _alcance(sesion)
    v = visita_model.obtener(id_visita, id_tenant, id_agronomo)
    if not v:
        raise ErrorValidacion("La visita no existe o no tienes permiso para editarla")

    # Si el cultivo no está en la lista, el formulario lo muestra como "Otro" + el nombre
    en_lista = v["cultivo"] in catalogos.CULTIVOS
    hallazgos = []
    for h in v["hallazgos"]:
        del_catalogo = catalogos.CATALOGO_HALLAZGOS.get(h["nombre"]) == h["tipo"]
        hallazgos.append({
            "nombre": h["nombre"] if del_catalogo else None,
            "otro": None if del_catalogo else h["nombre"],
            "tipo": h["tipo"], "severidad": h["severidad"], "recomendacion": h["recomendacion"],
        })
    return {
        "cliente": v["cliente"], "telefono": v["telefono"] or "",
        "finca": v["finca"], "zona": v["zona"] or "",
        "cultivo": v["cultivo"] if en_lista else catalogos.OPCION_OTRO_CULTIVO,
        "cultivo_otro": "" if en_lista else v["cultivo"],
        "variedad": v["variedad"] or "", "area": _numero_a_texto(v["area"]),
        "fecha_visita": v["fecha_visita"], "proxima_visita": v["proxima_visita"],
        "observaciones": v["observaciones"] or "", "costo": _numero_a_texto(v["costo"]),
        "hallazgos": hallazgos,
    }


def _numero_a_texto(valor) -> str:
    # 80000.00 -> "80000"   2.50 -> "2.5"   None -> ""
    if valor is None:
        return ""
    if valor == valor.to_integral_value():
        return str(int(valor))
    return format(Decimal(valor).normalize(), "f")


def actualizar_visita(sesion: Sesion, id_visita: str, datos: dict) -> None:
    id_tenant, id_agronomo = _alcance(sesion)
    d = _validar(datos)
    if not visita_model.actualizar_completa(id_visita, d, id_tenant, id_agronomo):
        raise ErrorValidacion("La visita no existe o no tienes permiso para editarla")


# --------------------------------------------------------------- historial
def listar_historial(sesion: Sesion, id_tenant_filtro: str | None = None) -> list[dict]:
    """Visitas ya formateadas para mostrar. id_tenant_filtro solo lo usa el administrador
    de la app (filtro por empresa); a un agrónomo se le ignora."""
    if sesion.es_super_admin:
        filas = visita_model.listar(id_tenant_filtro, None)
    else:
        id_tenant, id_agronomo = _alcance(sesion)
        filas = visita_model.listar(id_tenant, id_agronomo)
    return [
        {
            "id": v["id_visita"],
            "fecha": formatear_fecha(v["fecha_visita"]),
            "estado": v["estado_visita"],
            "empresa": v["empresa"],
            "cliente": v["cliente"],
            "agronomo": v["agronomo"],
            "finca": v["nombre_finca"],
            "cultivo": v["nombre_cultivo"],
            "variedad": v["variedad_cultivo"] or "—",
            "hallazgos": v["hallazgos"] or "Ninguno",
            "recomendaciones": v["recomendaciones"] or "Ninguna",
            "costo": formatear_moneda(v["costo_asistencia"]),
            "proxima": formatear_fecha(v["fecha_proxima_visita"]) if v["fecha_proxima_visita"] else None,
        }
        for v in filas
    ]


def eliminar_visita(sesion: Sesion, id_visita: str) -> None:
    id_tenant, id_agronomo = _alcance(sesion)
    if not visita_model.eliminar(id_visita, id_tenant, id_agronomo):
        raise ErrorValidacion("La visita no existe o no tienes permiso para eliminarla")
