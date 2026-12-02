# VISTA: historial de visitas.
# El agrónomo ve las suyas; el administrador de la app ve las de todas las empresas
# y puede filtrar por empresa. Los dos pueden editar y eliminar (dentro de su alcance).
#
# Ruta al abrir la pantalla o al filtrar:
#   historial_view.mostrar() -> visita_controller.listar_historial()
#     -> visita_model.listar() -> MySQL (vista v_visitas_detalle, con el filtro de empresa/agrónomo)
# Ruta al pulsar "Editar visita":
#   -> nav.visita(id)  (ver visita_view: obtener_para_editar / actualizar_visita)
# Ruta al confirmar "Eliminar":
#   historial_view.eliminar() -> visita_controller.eliminar_visita() -> visita_model.eliminar() -> MySQL
import flet as ft

from controllers import empresa_controller, visita_controller
from views import componentes as c


def mostrar(nav, id_tenant_filtro=None):
    page = nav.page
    s = nav.sesion
    nav.filtro_historial = id_tenant_filtro  # se recuerda para volver aquí después de editar o borrar
    page.clean()
    c.barra_superior(page, "Historial de Visitas", c.AZUL, volver=nav.principal)

    mensaje = ft.Text(size=14, weight=ft.FontWeight.BOLD, color="yellow")

    # ---- filtro por empresa (solo administrador de la app)
    filtro = []
    if s.es_super_admin:
        try:
            empresas = empresa_controller.listar(s)
        except Exception as ex:
            empresas = []
            mensaje.value = c.mensaje_de_error(ex)
        campo_empresa = ft.Dropdown(
            label="Filtrar por empresa", width=320, value=id_tenant_filtro or "todas",
            options=[c.opcion("todas", "Todas las empresas"),
                     *[c.opcion(e["id"], e["nombre"]) for e in empresas]])

        def filtrar(e):
            elegida = campo_empresa.value
            nav.historial(None if elegida in (None, "todas") else elegida)

        filtro = [c.borde(campo_empresa, c.AZUL), c.boton("Filtrar", c.VERDE, filtrar, 200)]

    try:
        visitas = visita_controller.listar_historial(s, id_tenant_filtro)
    except Exception as ex:
        visitas = []
        mensaje.value = c.mensaje_de_error(ex)

    def pedir_confirmacion(id_visita):
        def abrir(e):
            def cerrar(ev):
                c.cerrar_dialogo(page, dialogo)

            def eliminar(ev):
                c.cerrar_dialogo(page, dialogo)
                try:
                    visita_controller.eliminar_visita(s, id_visita)
                except Exception as ex:
                    mensaje.value = c.mensaje_de_error(ex)
                    page.update()
                    return
                nav.historial(id_tenant_filtro)

            dialogo = ft.AlertDialog(
                modal=True, title=ft.Text("¿Eliminar visita?"),
                content=ft.Text("Esta acción no se puede deshacer."),
                actions=[ft.TextButton("Cancelar", on_click=cerrar),
                         ft.TextButton("Eliminar", style=ft.ButtonStyle(color="red"), on_click=eliminar)],
                actions_alignment=ft.MainAxisAlignment.END)
            c.abrir_dialogo(page, dialogo)
        return abrir

    tarjetas = [*filtro, mensaje]
    if not visitas:
        tarjetas.append(ft.Text("No hay visitas registradas aún", color="white", size=16))
    for v in visitas:
        datos = [
            ft.Text(f"{v['fecha']} · {v['estado'].capitalize()}", weight=ft.FontWeight.BOLD, color=c.AZUL),
            *([ft.Text(f"Empresa: {v['empresa']}", weight=ft.FontWeight.BOLD)] if s.es_super_admin else []),
            ft.Text(f"Cliente: {v['cliente']}"),
            ft.Text(f"Agrónomo: {v['agronomo']}"),
            ft.Text(f"Finca: {v['finca']}"),
            ft.Text(f"Cultivo: {v['cultivo']} - Variedad: {v['variedad']}"),
            ft.Text(f"Hallazgos: {v['hallazgos']}"),
            ft.Text(f"Recomendaciones: {v['recomendaciones']}", italic=True, color="grey"),
            ft.Text(f"Costo: {v['costo']}"),
            ft.Text(f"Próxima visita: {v['proxima']}" if v["proxima"] else "Sin próxima visita"),
            c.boton("Editar visita", c.NARANJA, lambda e, i=v["id"]: nav.visita(i), 220),
            ft.OutlinedButton(
                content=ft.Row([ft.Icon(c.Icons.DELETE_OUTLINE, color="red"),
                                ft.Text("Eliminar visita", color="red")],
                               alignment=ft.MainAxisAlignment.CENTER),
                style=ft.ButtonStyle(side=ft.BorderSide(1, "red")),
                on_click=pedir_confirmacion(v["id"])),
        ]
        tarjetas.append(ft.Card(expand=True, content=ft.Container(padding=12, content=ft.Column(datos))))

    page.add(c.degradado(c.columna(tarjetas)))
    page.update()
