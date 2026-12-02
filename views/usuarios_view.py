"""VISTA de usuarios de la empresa (solo administradores).

Ruta: usuarios_view.crear -> usuario_controller.crear_agronomo (exige rol admin)
      -> usuario_model.crear -> MySQL (con el id_tenant del administrador logueado)
"""
import flet as ft

from controllers import usuario_controller
from views import componentes as c


def mostrar(nav):
    page = nav.page
    page.clean()
    c.barra_superior(page, "Usuarios de la empresa", c.NARANJA, volver=nav.principal)

    campo_nombres = ft.TextField(label="Nombres", width=300)
    campo_apellidos = ft.TextField(label="Apellidos", width=300)
    campo_email = ft.TextField(label="Correo (será su usuario)", width=300)
    campo_telefono = ft.TextField(label="Teléfono", width=300, input_filter=ft.NumbersOnlyInputFilter())
    campo_password = ft.TextField(label="Contraseña inicial", width=300, password=True, can_reveal_password=True)
    mensaje = ft.Text(size=14, weight=ft.FontWeight.BOLD, color="white")

    def crear(e):
        try:
            usuario_controller.crear_agronomo(nav.sesion, {
                "nombres": campo_nombres.value, "apellidos": campo_apellidos.value,
                "email": campo_email.value, "telefono": campo_telefono.value,
                "password": campo_password.value})
        except Exception as ex:
            mensaje.value = c.mensaje_de_error(ex)
            mensaje.color = "yellow"
            page.update()
            return
        nav.usuarios()  # recarga la lista con el nuevo agrónomo

    lista = []
    try:
        for u in usuario_controller.listar(nav.sesion):
            lista.append(ft.Container(padding=10, bgcolor="white", border_radius=8, content=ft.Column(
                spacing=2, controls=[
                    ft.Text(u["nombre"], weight=ft.FontWeight.BOLD),
                    ft.Text(f"{u['email']} · {u['rol']}" + ("" if u["activo"] else " · inactivo"))])))
    except Exception as ex:
        mensaje.value = c.mensaje_de_error(ex)
        mensaje.color = "yellow"

    page.add(c.degradado(
        c.columna([
            ft.Text("➕ Nuevo agrónomo", size=18, weight=ft.FontWeight.BOLD, color="white"),
            c.borde(campo_nombres, c.AZUL), c.borde(campo_apellidos, c.AZUL),
            c.borde(campo_email, c.VERDE), c.borde(campo_telefono, c.VERDE),
            c.borde(campo_password, c.NARANJA), mensaje,
            c.boton("Crear agrónomo", "green", crear, 220),
            ft.Divider(height=20),
            ft.Text("👥 Equipo", size=18, weight=ft.FontWeight.BOLD, color="white"),
            *lista,
        ])
    ))
    page.update()
