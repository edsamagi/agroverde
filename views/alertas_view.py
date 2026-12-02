# VISTA: alertas de próxima visita (solo agrónomos).
#
# Ruta al abrir: alertas_view.mostrar() -> alerta_controller.listar_alertas() -> visita_model.alertas() -> MySQL
# Ruta al pulsar "Marcar como visitado":
#   alertas_view.atender() -> alerta_controller.marcar_atendida() -> visita_model.marcar_atendida() -> MySQL
import flet as ft

from controllers import alerta_controller
from views import componentes as c

# El controlador dice si la alerta está vencida, es de hoy o es próxima; aquí solo se elige el texto y el color
_ETIQUETA = {
    "vencida": lambda d: (f"⚠️ Vencida hace {abs(d)} día(s)", "red"),
    "hoy": lambda d: ("Programada para hoy", "blue"),
    "proxima": lambda d: (f"🔵 En {d} día(s)", c.AZUL),
}


def mostrar(nav):
    page = nav.page
    page.clean()
    c.barra_superior(page, "Alertas de Próxima Visita", c.ROJO, volver=nav.principal)

    mensaje = ft.Text(size=14, weight=ft.FontWeight.BOLD, color="yellow")
    try:
        alertas = alerta_controller.listar_alertas(nav.sesion)
    except Exception as ex:
        alertas = []
        mensaje.value = c.mensaje_de_error(ex)

    def atender(id_visita):
        def manejar(e):
            try:
                alerta_controller.marcar_atendida(nav.sesion, id_visita)
            except Exception as ex:
                mensaje.value = c.mensaje_de_error(ex)
                page.update()
                return
            nav.alertas()
        return manejar

    tarjetas = [mensaje]
    if not alertas:
        tarjetas.append(ft.Container(padding=20, content=ft.Text(
            "No tienes visitas pendientes en los próximos 15 días.", size=16, color="white")))
    for a in alertas:
        texto, color = _ETIQUETA[a["estado"]](a["dias"])
        tarjetas.append(ft.Container(padding=14, bgcolor="white", border_radius=10,
            content=ft.Column(spacing=6, controls=[
                ft.Text(a["cliente"], size=16, weight=ft.FontWeight.BOLD),
                ft.Text(f"Cultivo: {a['cultivo']}  |  Finca: {a['finca']}"),
                ft.Text(f"Fecha programada: {a['fecha']}"),
                ft.Text(f"Última recomendación: {a['recomendaciones']}"),
                ft.Text(texto, color=color, weight=ft.FontWeight.BOLD),
                c.boton("Marcar como visitado", c.VERDE, atender(a["id"]), 220),
            ])))

    page.add(ft.Container(expand=True, bgcolor=c.ROJO, padding=16,
                          content=ft.Column(spacing=12, scroll=ft.ScrollMode.AUTO, controls=tarjetas)))
    page.update()
