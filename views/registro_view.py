# VISTA: registro de un agrónomo.
# El agrónomo elige la empresa con la que trabaja; las empresas las crea el administrador de la app.
#
# Ruta al abrir la pantalla (llenar la lista de empresas):
#   registro_view.mostrar() -> auth_controller.empresas_para_registro() -> tenant_model.listar_activas() -> MySQL
# Ruta al pulsar "Crear cuenta":
#   registro_view.crear_cuenta()
#     -> auth_controller.registrar_agronomo()   valida datos, comprueba la empresa, hashea la clave
#     -> usuario_model.crear()                  INSERT en usuarios con rol AGRONOMO
#     -> MySQL
import flet as ft

from controllers import auth_controller
from views import componentes as c


def mostrar(nav):
    page = nav.page
    page.clean()
    page.appbar = None

    mensaje = ft.Text(size=14, weight=ft.FontWeight.BOLD)

    try:
        empresas = auth_controller.empresas_para_registro()
    except Exception as ex:
        empresas = []
        mensaje.value = c.mensaje_de_error(ex)
        mensaje.color = "yellow"
    if not empresas and not mensaje.value:
        mensaje.value = "Aún no hay empresas registradas. Pídele al administrador de la app que registre la tuya."
        mensaje.color = "yellow"

    campo_empresa = ft.Dropdown(label="Empresa con la que trabajas", width=280,
                                options=[c.opcion(e["id"], e["nombre"]) for e in empresas])
    campo_nombres = ft.TextField(label="Nombres", width=280)
    campo_apellidos = ft.TextField(label="Apellidos", width=280)
    campo_email = ft.TextField(label="Correo (será tu usuario)", width=280)
    campo_telefono = ft.TextField(label="Teléfono móvil", width=280, input_filter=ft.NumbersOnlyInputFilter())
    campo_password = ft.TextField(label="Contraseña", hint_text="Mínimo 6 caracteres", width=280,
                                  password=True, can_reveal_password=True)
    campo_confirmar = ft.TextField(label="Confirma la contraseña", width=280,
                                   password=True, can_reveal_password=True)

    def crear_cuenta(e):
        datos = {
            "id_tenant": campo_empresa.value,
            "nombres": campo_nombres.value, "apellidos": campo_apellidos.value,
            "email": campo_email.value, "telefono": campo_telefono.value,
            "password": campo_password.value, "confirmar": campo_confirmar.value,
        }
        try:
            auth_controller.registrar_agronomo(datos)
            mensaje.value = "Registro exitoso, ya puedes ingresar"
            mensaje.color = "white"
        except Exception as ex:
            mensaje.value = c.mensaje_de_error(ex)
            mensaje.color = "red"
        page.update()

    page.add(c.degradado(
        c.columna([
            ft.Text("📋 Registro de agrónomo", size=28, weight=ft.FontWeight.BOLD, color="white"),
            ft.Divider(height=10, color="transparent"),
            campo_empresa, campo_nombres, campo_apellidos, campo_email, campo_telefono,
            campo_password, campo_confirmar, mensaje,
            c.boton("Crear cuenta", "green", crear_cuenta),
            c.enlace("¿Ya tienes cuenta? Inicia sesión", lambda e: nav.login()),
        ])
    ))
    page.update()
