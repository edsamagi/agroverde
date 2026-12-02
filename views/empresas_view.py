# VISTA: empresas (solo administrador de la app).
#
# Ruta al crear una empresa:
#   empresas_view.crear() -> empresa_controller.crear() (exige rol admin, valida NIT)
#     -> tenant_model.crear() -> MySQL (INSERT en tenants)
# Ruta al activar / desactivar:
#   empresas_view.cambiar() -> empresa_controller.cambiar_estado() -> tenant_model.cambiar_estado()
# Una empresa desactivada ya no aparece en el registro de agrónomos y sus usuarios no pueden ingresar.
import flet as ft

from controllers import empresa_controller
from views import componentes as c


def mostrar(nav):
    page = nav.page
    page.clean()
    c.barra_superior(page, "Empresas", c.NARANJA, volver=nav.principal)

    campo_nombre = ft.TextField(label="Nombre de la empresa", width=300)
    campo_nit = ft.TextField(label="NIT / RUT", width=300)
    campo_telefono = ft.TextField(label="Teléfono", width=300, input_filter=ft.NumbersOnlyInputFilter())
    mensaje = ft.Text(size=14, weight=ft.FontWeight.BOLD, color="white")

    def crear(e):
        try:
            empresa_controller.crear(nav.sesion, {
                "nombre": campo_nombre.value, "nit": campo_nit.value, "telefono": campo_telefono.value})
        except Exception as ex:
            mensaje.value = c.mensaje_de_error(ex)
            mensaje.color = "yellow"
            page.update()
            return
        nav.empresas()  # se recarga la pantalla para ver la empresa en la lista

    def cambiar(id_empresa, activar):
        def manejar(e):
            try:
                empresa_controller.cambiar_estado(nav.sesion, id_empresa, activar)
            except Exception as ex:
                mensaje.value = c.mensaje_de_error(ex)
                mensaje.color = "yellow"
                page.update()
                return
            nav.empresas()
        return manejar

    lista = []
    try:
        for emp in empresa_controller.listar(nav.sesion):
            lista.append(ft.Container(padding=10, bgcolor="white", border_radius=8, content=ft.Column(
                spacing=4, controls=[
                    ft.Text(emp["nombre"], weight=ft.FontWeight.BOLD),
                    ft.Text(f"NIT: {emp['nit']}  |  Tel: {emp['telefono']}"),
                    ft.Text("Activa" if emp["activa"] else "Inactiva",
                            color=c.VERDE if emp["activa"] else "red"),
                    c.boton("Desactivar" if emp["activa"] else "Activar",
                            "red" if emp["activa"] else c.VERDE,
                            cambiar(emp["id"], not emp["activa"]), 160),
                ])))
    except Exception as ex:
        mensaje.value = c.mensaje_de_error(ex)
        mensaje.color = "yellow"

    page.add(c.degradado(
        c.columna([
            ft.Text("➕ Nueva empresa", size=18, weight=ft.FontWeight.BOLD, color="white"),
            c.borde(campo_nombre, c.AZUL), c.borde(campo_nit, c.VERDE), c.borde(campo_telefono, c.NARANJA),
            mensaje,
            c.boton("Crear empresa", "green", crear, 220),
            ft.Divider(height=20),
            ft.Text("🏢 Empresas registradas", size=18, weight=ft.FontWeight.BOLD, color="white"),
            *lista,
        ])
    ))
    page.update()
