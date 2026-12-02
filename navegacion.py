# Navegador: abre cada pantalla y guarda la sesión del usuario que inició sesión.
# Las vistas reciben `nav` y lo usan para cambiar de pantalla (nav.historial(), nav.visita(), ...).
# Las vistas se importan dentro de cada método para evitar importaciones circulares.
import flet as ft

from sesion import Sesion


class Navegador:
    def __init__(self, page: ft.Page):
        self.page = page
        self.sesion: Sesion | None = None
        self.filtro_historial = None  # empresa elegida en el historial (solo la usa el administrador)

    def _preparar(self):
        self.page.overlay.clear()  # quita lo que haya dejado la pantalla anterior

    def login(self):
        from views import login_view
        self._preparar()
        login_view.mostrar(self)

    def registro(self):
        from views import registro_view
        self._preparar()
        registro_view.mostrar(self)

    def principal(self):
        from views import principal_view
        self._preparar()
        principal_view.mostrar(self)

    def visita(self, id_visita=None):
        # sin id: visita nueva; con id: se abre para editar
        from views import visita_view
        self._preparar()
        visita_view.mostrar(self, id_visita)

    def historial(self, id_tenant_filtro=None):
        from views import historial_view
        self._preparar()
        historial_view.mostrar(self, id_tenant_filtro)

    def alertas(self):
        from views import alertas_view
        self._preparar()
        alertas_view.mostrar(self)

    def empresas(self):
        from views import empresas_view
        self._preparar()
        empresas_view.mostrar(self)

    def cerrar_sesion(self):
        self.sesion = None
        self.filtro_historial = None
        self.login()
