# CONTROLADOR de acceso: login y registro de agrónomos.
# Valida lo que llega de la vista, aplica las reglas y le pide los datos al modelo.
# No tiene SQL (eso es del modelo) ni widgets de Flet (eso es de la vista).
import re

from controllers import seguridad
from controllers.utilidades import texto_o_none
from errores import ErrorPermiso, ErrorValidacion
from models import tenant_model, usuario_model
from sesion import ROL_AGRONOMO, ROL_SUPER_ADMIN, Sesion

_EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
MIN_PASSWORD = 6
ROLES_CON_ACCESO = (ROL_SUPER_ADMIN, ROL_AGRONOMO)  # TENANT_ADMIN y CLIENTE existen en la BD pero la app no los usa


def iniciar_sesion(email: str, password: str) -> Sesion:
    email = (email or "").strip().lower()
    if not email or not password:
        raise ErrorValidacion("Completa todos los campos")

    usuario = usuario_model.buscar_por_email(email)
    # Mismo mensaje si el correo no existe o la clave falla, para no decir cuáles correos están registrados
    if not usuario or not seguridad.verificar(password, usuario["password_hash"]):
        raise ErrorValidacion("Correo o contraseña incorrectos")

    if not usuario["estado_activo"]:
        raise ErrorPermiso("Tu cuenta está inactiva")
    if usuario["rol"] not in ROLES_CON_ACCESO:
        raise ErrorPermiso("Tu rol no tiene acceso a la aplicación")

    # Todo el que no sea administrador de la app debe tener una empresa activa.
    # Esta regla es importante: si un agrónomo llegara sin empresa, las consultas
    # lo tratarían como "sin filtro" y vería datos de todas las empresas.
    if usuario["rol"] != ROL_SUPER_ADMIN:
        if usuario["id_tenant"] is None:
            raise ErrorPermiso("Tu usuario no tiene empresa asignada")
        if not usuario["tenant_activo"]:
            raise ErrorPermiso("Tu empresa está inactiva")

    return Sesion(
        id_usuario=usuario["id_usuario"],
        id_tenant=usuario["id_tenant"],
        rol=usuario["rol"],
        nombre=f"{usuario['nombres']} {usuario['apellidos']}",
        empresa=usuario["nombre_empresa"],
    )


def empresas_para_registro() -> list[dict]:
    # Se llama antes de iniciar sesión (pantalla de registro), por eso no recibe sesión.
    return [{"id": e["id_tenant"], "nombre": e["nombre_empresa"]} for e in tenant_model.listar_activas()]


def registrar_agronomo(datos: dict) -> None:
    id_empresa = datos.get("id_tenant")
    nombres = (datos.get("nombres") or "").strip()
    apellidos = (datos.get("apellidos") or "").strip()
    email = (datos.get("email") or "").strip().lower()
    password = datos.get("password") or ""

    if not id_empresa:
        raise ErrorValidacion("Selecciona la empresa con la que trabajas")
    if not all([nombres, apellidos, email, password]):
        raise ErrorValidacion("Completa todos los campos obligatorios")
    if not _EMAIL.match(email):
        raise ErrorValidacion("El correo no es válido")
    if len(password) < MIN_PASSWORD:
        raise ErrorValidacion(f"La contraseña debe tener mínimo {MIN_PASSWORD} caracteres")
    if password != datos.get("confirmar"):
        raise ErrorValidacion("Las contraseñas no coinciden")
    # La empresa viene de una lista, pero igual se comprueba que exista y esté activa
    if not tenant_model.buscar_activa(id_empresa):
        raise ErrorValidacion("La empresa seleccionada no está disponible")
    if usuario_model.existe_email(email):
        raise ErrorValidacion("Ese correo ya está registrado")

    # El rol siempre es AGRONOMO: por este registro no se puede crear un administrador
    usuario_model.crear(id_empresa, ROL_AGRONOMO, nombres, apellidos, email,
                        texto_o_none(datos.get("telefono")), seguridad.hashear(password))
