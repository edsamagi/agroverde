"""CONTROLADOR de usuarios de la empresa (solo administradores)."""
import re

from controllers import seguridad
from controllers.auth_controller import MIN_PASSWORD
from controllers.utilidades import texto_o_none
from errores import ErrorPermiso, ErrorValidacion
from models import usuario_model
from sesion import ROL_AGRONOMO, Sesion

_EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _exigir_admin(sesion: Sesion) -> None:
    if not sesion.es_admin:
        raise ErrorPermiso("Solo el administrador de la empresa puede gestionar usuarios")


def listar(sesion: Sesion) -> list[dict]:
    _exigir_admin(sesion)
    return [
        {"nombre": f"{u['nombres']} {u['apellidos']}", "email": u["email"],
         "rol": u["rol"], "activo": bool(u["estado_activo"])}
        for u in usuario_model.listar_por_tenant(sesion.id_tenant)
    ]


def crear_agronomo(sesion: Sesion, datos: dict) -> None:
    _exigir_admin(sesion)
    nombres = (datos.get("nombres") or "").strip()
    apellidos = (datos.get("apellidos") or "").strip()
    email = (datos.get("email") or "").strip().lower()
    password = datos.get("password") or ""

    if not all([nombres, apellidos, email, password]):
        raise ErrorValidacion("Completa todos los campos obligatorios")
    if not _EMAIL.match(email):
        raise ErrorValidacion("El correo no es válido")
    if len(password) < MIN_PASSWORD:
        raise ErrorValidacion(f"La contraseña debe tener mínimo {MIN_PASSWORD} caracteres")
    if usuario_model.existe_email(email):
        raise ErrorValidacion("Ese correo ya está registrado")

    # El tenant es el del administrador que está logueado, no uno elegido en el formulario
    usuario_model.crear(sesion.id_tenant, ROL_AGRONOMO, nombres, apellidos, email,
                        texto_o_none(datos.get("telefono")), seguridad.hashear(password))
