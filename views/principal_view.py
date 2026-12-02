# VISTA: menú principal. Solo navegación; el menú cambia según el rol de la sesión.
import flet as ft

from views import componentes as c


def mostrar(nav):
    page = nav.page
    s = nav.sesion
    page.clean()
    page.bgcolor = None
    c.barra_superior(page, "Bitácora de Visitas", c.AZUL)

    if s.es_super_admin:
        # administrador de la app: gestiona empresas y revisa/edita visitas, no registra visitas
        botones = [
            c.boton("Empresas", c.NARANJA, lambda e: nav.empresas(), 220),
            c.boton("Historial de visitas", c.VERDE, lambda e: nav.historial(), 220),
        ]
        subtitulo = "Administrador de la app"
    else:
        botones = [
            c.boton("Nueva visita", c.AZUL, lambda e: nav.visita(), 220),
            c.boton("Ver historial", c.VERDE, lambda e: nav.historial(), 220),
            c.boton("Alertas", c.ROJO, lambda e: nav.alertas(), 220),
        ]
        subtitulo = s.empresa
    botones.append(c.boton("Cerrar sesión", "red", lambda e: nav.cerrar_sesion(), 220))

    page.add(c.degradado(
        c.columna([
            ft.Text(f"Hola, {s.nombre} 🌱", size=24, weight=ft.FontWeight.BOLD, color="white"),
            ft.Text(subtitulo, size=16, color="white"),
            ft.Divider(height=20, color="transparent"),
            *botones,
        ], centrado_vertical=True)
    ))
    page.update()
