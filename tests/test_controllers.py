# Pruebas de los controladores con el modelo simulado (no necesitan MySQL).
# Sirven para comprobar las reglas: roles, empresa tomada de la sesión, validaciones.
import datetime
from decimal import Decimal

import pytest

from controllers import (alerta_controller, auth_controller, empresa_controller,
                         seguridad, visita_controller)
from errores import ErrorPermiso, ErrorValidacion
from models import tenant_model, usuario_model, visita_model
from sesion import Sesion

# hash de "Agro2026*" (el mismo de seed.sql)
SEED_HASH = ("pbkdf2_sha256$200000$a1b2c3d4e5f60718293a4b5c6d7e8f90$"
             "27bd64c4a744a8b308d7ea18046f16288d00c0f7dc65e2e99cd1d4dc1050faa2")

ADMIN = Sesion("u-admin", None, "SUPER_ADMIN", "Administrador AgroRécord", None)
AGRO = Sesion("u-agro", "T1", "AGRONOMO", "Iván Ramírez", "Agroverde")


# ---------------------------------------------------------------- seguridad
def test_hash_del_seed_funciona_y_clave_mala_falla():
    assert seguridad.verificar("Agro2026*", SEED_HASH)
    assert not seguridad.verificar("otra", SEED_HASH)
    assert not seguridad.verificar("x", "basura")


def test_hashear_y_verificar():
    h = seguridad.hashear("secreta1")
    assert h != "secreta1" and seguridad.verificar("secreta1", h)


# --------------------------------------------------------------------- login
def _usuario(**extra):
    base = {"id_usuario": "u1", "id_tenant": "T1", "rol": "AGRONOMO", "nombres": "Iván",
            "apellidos": "Ramírez", "password_hash": SEED_HASH, "estado_activo": 1,
            "tenant_activo": 1, "nombre_empresa": "Agroverde"}
    base.update(extra)
    return base


def test_login_agronomo(monkeypatch):
    monkeypatch.setattr(usuario_model, "buscar_por_email", lambda e: _usuario())
    s = auth_controller.iniciar_sesion(" IVAN@agroverde.com ", "Agro2026*")
    assert (s.id_tenant, s.rol, s.nombre, s.empresa) == ("T1", "AGRONOMO", "Iván Ramírez", "Agroverde")


def test_login_administrador_de_la_app_no_tiene_empresa(monkeypatch):
    admin = _usuario(rol="SUPER_ADMIN", id_tenant=None, tenant_activo=None, nombre_empresa=None)
    monkeypatch.setattr(usuario_model, "buscar_por_email", lambda e: admin)
    s = auth_controller.iniciar_sesion("admin@agrorecord.com", "Agro2026*")
    assert s.es_super_admin and s.id_tenant is None and s.empresa is None


def test_login_clave_incorrecta_y_correo_inexistente_dan_el_mismo_mensaje(monkeypatch):
    monkeypatch.setattr(usuario_model, "buscar_por_email", lambda e: _usuario())
    with pytest.raises(ErrorValidacion) as a:
        auth_controller.iniciar_sesion("a@b.co", "mala")
    monkeypatch.setattr(usuario_model, "buscar_por_email", lambda e: None)
    with pytest.raises(ErrorValidacion) as b:
        auth_controller.iniciar_sesion("a@b.co", "mala")
    assert str(a.value) == str(b.value)


@pytest.mark.parametrize("cambio", [
    {"tenant_activo": 0},            # empresa desactivada
    {"estado_activo": 0},            # usuario inactivo
    {"id_tenant": None},             # agrónomo sin empresa: se rechaza (si no, vería todo)
    {"rol": "TENANT_ADMIN"},         # rol que la app no usa
])
def test_login_rechazado(monkeypatch, cambio):
    monkeypatch.setattr(usuario_model, "buscar_por_email", lambda e: _usuario(**cambio))
    with pytest.raises(ErrorPermiso):
        auth_controller.iniciar_sesion("a@b.co", "Agro2026*")


def test_login_campos_vacios():
    with pytest.raises(ErrorValidacion):
        auth_controller.iniciar_sesion("", "")


# ------------------------------------------------- registro de agrónomo
def _registro(**extra):
    d = {"id_tenant": "T1", "nombres": "Ana", "apellidos": "Ríos", "email": "ana@agro.co",
         "password": "clave123", "confirmar": "clave123"}
    d.update(extra)
    return d


def _simular_registro(monkeypatch, empresa_activa=True, email_existe=False):
    guardado = []
    monkeypatch.setattr(tenant_model, "buscar_activa", lambda i: {"id_tenant": i} if empresa_activa else None)
    monkeypatch.setattr(usuario_model, "existe_email", lambda e: email_existe)
    monkeypatch.setattr(usuario_model, "crear", lambda *a: guardado.append(a))
    return guardado


def test_registro_agronomo_guarda_con_empresa_elegida_y_rol_agronomo(monkeypatch):
    guardado = _simular_registro(monkeypatch)
    auth_controller.registrar_agronomo(_registro())
    id_tenant, rol, *_, password_hash = guardado[0]
    assert (id_tenant, rol) == ("T1", "AGRONOMO")
    assert password_hash.startswith("pbkdf2_sha256$") and "clave123" not in password_hash


@pytest.mark.parametrize("cambio", [
    {"id_tenant": None}, {"email": "malo"}, {"nombres": ""},
    {"password": "123", "confirmar": "123"}, {"confirmar": "distinta"},
])
def test_registro_agronomo_rechaza_datos_invalidos(monkeypatch, cambio):
    _simular_registro(monkeypatch)
    with pytest.raises(ErrorValidacion):
        auth_controller.registrar_agronomo(_registro(**cambio))


def test_registro_rechaza_empresa_inactiva_y_correo_repetido(monkeypatch):
    _simular_registro(monkeypatch, empresa_activa=False)
    with pytest.raises(ErrorValidacion):
        auth_controller.registrar_agronomo(_registro())
    _simular_registro(monkeypatch, email_existe=True)
    with pytest.raises(ErrorValidacion):
        auth_controller.registrar_agronomo(_registro())


# ------------------------------------------------------------------ empresas
def test_solo_el_administrador_gestiona_empresas(monkeypatch):
    monkeypatch.setattr(tenant_model, "listar", lambda: [])
    monkeypatch.setattr(tenant_model, "existe_nit", lambda n: False)
    monkeypatch.setattr(tenant_model, "crear", lambda *a: pytest.fail("no debió crear"))
    monkeypatch.setattr(tenant_model, "cambiar_estado", lambda *a: pytest.fail("no debió cambiar"))
    with pytest.raises(ErrorPermiso):
        empresa_controller.listar(AGRO)
    with pytest.raises(ErrorPermiso):
        empresa_controller.crear(AGRO, {"nombre": "X", "nit": "1"})
    with pytest.raises(ErrorPermiso):
        empresa_controller.cambiar_estado(AGRO, "T1", False)


def test_administrador_crea_empresa(monkeypatch):
    creadas = []
    monkeypatch.setattr(tenant_model, "existe_nit", lambda n: False)
    monkeypatch.setattr(tenant_model, "crear", lambda *a: creadas.append(a))
    empresa_controller.crear(ADMIN, {"nombre": " Agro Sur ", "nit": "900-1", "telefono": "310 111"})
    assert creadas == [("Agro Sur", "900-1", "310111")]


def test_empresa_con_nit_repetido_o_datos_vacios(monkeypatch):
    monkeypatch.setattr(tenant_model, "existe_nit", lambda n: True)
    with pytest.raises(ErrorValidacion):
        empresa_controller.crear(ADMIN, {"nombre": "X", "nit": "1"})
    with pytest.raises(ErrorValidacion):
        empresa_controller.crear(ADMIN, {"nombre": "", "nit": "1"})


# -------------------------------------------------------------------- visitas
def _form(**extra):
    d = {"cliente": " Sebastián ", "telefono": "310-123 4567", "finca": "", "cultivo": "Café",
         "fecha_visita": datetime.datetime.now(), "costo": "$80.000", "area": "2,5",
         "hallazgos": [{"nombre": "Roya", "severidad": "ALTO", "recomendacion": "Fungicida"},
                       {"nombre": None, "otro": None}]}
    d.update(extra)
    return d


def test_registrar_visita_usa_empresa_y_agronomo_de_la_sesion(monkeypatch):
    llamada = {}
    monkeypatch.setattr(visita_model, "registrar_completa", lambda t, a, d: llamada.update(t=t, a=a, d=d))
    visita_controller.registrar_visita(AGRO, _form())
    assert (llamada["t"], llamada["a"]) == ("T1", "u-agro")
    d = llamada["d"]
    assert d["cliente"] == "Sebastián" and d["telefono"] == "3101234567"
    assert d["finca"] == "Finca principal"
    assert str(d["costo"]) == "80000" and str(d["area"]) == "2.5"
    assert d["estado"] == "COMPLETADA"
    assert len(d["hallazgos"]) == 1 and d["hallazgos"][0]["tipo"] == "ENFERMEDAD"


def test_el_administrador_de_la_app_no_registra_visitas(monkeypatch):
    monkeypatch.setattr(visita_model, "registrar_completa", lambda *a: pytest.fail("no debió guardar"))
    with pytest.raises(ErrorPermiso):
        visita_controller.registrar_visita(ADMIN, _form())


def test_fecha_futura_queda_programada(monkeypatch):
    llamada = {}
    monkeypatch.setattr(visita_model, "registrar_completa", lambda t, a, d: llamada.update(d=d))
    visita_controller.registrar_visita(AGRO, _form(fecha_visita=datetime.datetime.now() + datetime.timedelta(days=3)))
    assert llamada["d"]["estado"] == "PROGRAMADA"


INVALIDOS = [
    {"cliente": "  "}, {"cultivo": None}, {"cultivo": "Otro", "cultivo_otro": ""},
    {"fecha_visita": None}, {"costo": "abc"}, {"area": "0"},
    {"proxima_visita": datetime.datetime.now() - datetime.timedelta(days=5)},
    {"hallazgos": [{"nombre": "Roya", "otro": "Algo"}]},
    {"hallazgos": [{"nombre": None, "otro": "Raro", "tipo": None}]},
    {"hallazgos": [{"nombre": "Inventado"}]},
]


@pytest.mark.parametrize("cambio", INVALIDOS)
def test_registrar_visita_rechaza_datos_invalidos(cambio, monkeypatch):
    monkeypatch.setattr(visita_model, "registrar_completa", lambda *a: pytest.fail("no debió guardar"))
    with pytest.raises(ErrorValidacion):
        visita_controller.registrar_visita(AGRO, _form(**cambio))


# ---- historial y alcance (quién ve qué)
def test_alcance_del_historial(monkeypatch):
    llamadas = []
    monkeypatch.setattr(visita_model, "listar", lambda t, a: llamadas.append((t, a)) or [])
    visita_controller.listar_historial(AGRO)                 # agrónomo: su empresa y solo lo suyo
    visita_controller.listar_historial(AGRO, "T2")           # un agrónomo no puede pedir otra empresa
    visita_controller.listar_historial(ADMIN)                # admin: todas las empresas
    visita_controller.listar_historial(ADMIN, "T2")          # admin: filtrando una empresa
    assert llamadas == [("T1", "u-agro"), ("T1", "u-agro"), (None, None), ("T2", None)]


def test_agronomo_sin_empresa_no_ve_nada(monkeypatch):
    monkeypatch.setattr(visita_model, "listar", lambda t, a: pytest.fail("no debió consultar"))
    sin_empresa = Sesion("u-x", None, "AGRONOMO", "X", None)
    with pytest.raises(ErrorPermiso):
        visita_controller.listar_historial(sin_empresa)


def test_historial_formatea_para_la_vista(monkeypatch):
    fila = {"id_visita": "v1", "fecha_visita": datetime.datetime(2026, 11, 20, 9), "estado_visita": "COMPLETADA",
            "empresa": "Agroverde", "cliente": "Ana", "agronomo": "Iván", "nombre_finca": "La Esperanza",
            "nombre_cultivo": "Café", "variedad_cultivo": None, "hallazgos": None, "recomendaciones": None,
            "costo_asistencia": Decimal("80000.00"), "fecha_proxima_visita": None}
    monkeypatch.setattr(visita_model, "listar", lambda t, a: [fila])
    v = visita_controller.listar_historial(ADMIN)[0]
    assert v["fecha"] == "20/11/2026" and v["costo"] == "$80.000" and v["empresa"] == "Agroverde"
    assert v["variedad"] == "—" and v["hallazgos"] == "Ninguno" and v["proxima"] is None


# ---- editar y eliminar
def test_actualizar_visita_pasa_el_alcance_al_modelo(monkeypatch):
    llamadas = []
    monkeypatch.setattr(visita_model, "actualizar_completa",
                        lambda i, d, t, a: llamadas.append((i, t, a)) or True)
    visita_controller.actualizar_visita(AGRO, "v1", _form())
    visita_controller.actualizar_visita(ADMIN, "v1", _form())
    assert llamadas == [("v1", "T1", "u-agro"), ("v1", None, None)]


def test_actualizar_visita_ajena_o_inexistente_da_error(monkeypatch):
    monkeypatch.setattr(visita_model, "actualizar_completa", lambda i, d, t, a: False)
    with pytest.raises(ErrorValidacion):
        visita_controller.actualizar_visita(AGRO, "v-de-otro", _form())


@pytest.mark.parametrize("cambio", INVALIDOS)
def test_actualizar_visita_valida_igual_que_registrar(cambio, monkeypatch):
    monkeypatch.setattr(visita_model, "actualizar_completa", lambda *a: pytest.fail("no debió guardar"))
    with pytest.raises(ErrorValidacion):
        visita_controller.actualizar_visita(AGRO, "v1", _form(**cambio))


def test_obtener_para_editar_arma_el_formulario(monkeypatch):
    guardada = {
        "cliente": "Ana", "telefono": None, "finca": "La Esperanza", "zona": None,
        "cultivo": "Cacao", "variedad": None, "area": Decimal("2.50"),
        "fecha_visita": datetime.datetime(2026, 11, 20, 9), "proxima_visita": datetime.date(2026, 12, 5),
        "observaciones": None, "costo": Decimal("80000.00"),
        "hallazgos": [
            {"tipo": "ENFERMEDAD", "nombre": "Roya", "severidad": "ALTO", "recomendacion": "Fungicida"},
            {"tipo": "PLAGA", "nombre": "Chinche raro", "severidad": "BAJO", "recomendacion": None},
        ],
    }
    monkeypatch.setattr(visita_model, "obtener", lambda i, t, a: guardada)
    f = visita_controller.obtener_para_editar(AGRO, "v1")
    assert f["cultivo"] == "Otro" and f["cultivo_otro"] == "Cacao"      # cultivo fuera de la lista
    assert f["area"] == "2.5" and f["costo"] == "80000"
    assert f["hallazgos"][0]["nombre"] == "Roya" and f["hallazgos"][0]["otro"] is None
    assert f["hallazgos"][1]["nombre"] is None and f["hallazgos"][1]["otro"] == "Chinche raro"


def test_obtener_para_editar_inexistente(monkeypatch):
    monkeypatch.setattr(visita_model, "obtener", lambda i, t, a: None)
    with pytest.raises(ErrorValidacion):
        visita_controller.obtener_para_editar(AGRO, "nada")


def test_eliminar_respeta_el_alcance(monkeypatch):
    llamadas = []
    monkeypatch.setattr(visita_model, "eliminar", lambda i, t, a: llamadas.append((t, a)) or True)
    visita_controller.eliminar_visita(AGRO, "v1")
    visita_controller.eliminar_visita(ADMIN, "v1")
    assert llamadas == [("T1", "u-agro"), (None, None)]
    monkeypatch.setattr(visita_model, "eliminar", lambda i, t, a: False)
    with pytest.raises(ErrorValidacion):
        visita_controller.eliminar_visita(AGRO, "v-de-otro")


# -------------------------------------------------------------------- alertas
def test_estados_de_alerta(monkeypatch):
    hoy = datetime.date.today()
    filas = [{"id_visita": str(d), "cliente": "X", "nombre_finca": "F", "nombre_cultivo": "C",
              "fecha_proxima_visita": hoy + datetime.timedelta(days=d), "dias": d, "recomendaciones": None}
             for d in (-2, 0, 5)]
    monkeypatch.setattr(visita_model, "alertas", lambda dias, t, a: filas)
    assert [a["estado"] for a in alerta_controller.listar_alertas(AGRO)] == ["vencida", "hoy", "proxima"]


def test_el_administrador_no_tiene_alertas(monkeypatch):
    monkeypatch.setattr(visita_model, "alertas", lambda *a: pytest.fail("no debió consultar"))
    with pytest.raises(ErrorPermiso):
        alerta_controller.listar_alertas(ADMIN)
    with pytest.raises(ErrorPermiso):
        alerta_controller.marcar_atendida(ADMIN, "v1")
