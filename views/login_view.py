# VISTA: inicio de sesión.
#
# Ruta al pulsar "Ingresar":
#   login_view.ingresar()
#     -> auth_controller.iniciar_sesion()      revisa campos, clave (hash) y estado de cuenta/empresa
#     -> usuario_model.buscar_por_email()      SELECT en usuarios + tenants
#     -> MySQL
import flet as ft

from controllers import auth_controller
from views import componentes as c


def mostrar(nav):
    page = nav.page
    page.clean()
    page.bgcolor = None
    page.appbar = None

    campo_email = ft.TextField(label="Correo", hint_text="correo@empresa.com", width=280)
    campo_password = ft.TextField(label="Contraseña", width=280, password=True, can_reveal_password=True)
    mensaje = ft.Text(size=14, weight=ft.FontWeight.BOLD)

    def ingresar(e):
        try:
            # la vista solo entrega lo que escribió el usuario; las validaciones son del controlador
            nav.sesion = auth_controller.iniciar_sesion(campo_email.value, campo_password.value)
        except Exception as ex:
            mensaje.value = c.mensaje_de_error(ex)
            mensaje.color = "red"
            campo_password.value = ""
            page.update()
            return
        nav.principal()

    campo_password.on_submit = ingresar  # Enter en la clave también ingresa

    page.add(c.degradado(
        c.columna([
            ft.Text("AgroRécord", size=40, weight=ft.FontWeight.BOLD, color="white"),
            ft.Text("Bienvenido Agrónomo", size=18, color="white"),
            ft.Divider(height=20, color="transparent"),
            campo_email, campo_password, mensaje,
            c.boton("Ingresar", "green", ingresar),
            c.enlace("¿Agrónomo aún no estás registrado? Regístrate aquí", lambda e: nav.registro()),
        ], centrado_vertical=True)
    ))
    page.update()
