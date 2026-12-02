# Punto de entrada de AgroRécord: configura la ventana y abre el login.
# Capas:  views/ (pantallas)  ->  controllers/ (reglas)  ->  models/ (SQL)  ->  db/ (conexión MySQL)
import flet as ft

from navegacion import Navegador


def main(page: ft.Page):
    page.title = "AgroRécord"
    page.padding = 0
    page.spacing = 0
    page.expand = True
    page.window.maximized = True
    page.theme_mode = ft.ThemeMode.SYSTEM

    Navegador(page).login()  # primera pantalla que ve el usuario


ft.run(main)
