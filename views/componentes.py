# Piezas de interfaz que usan varias pantallas. Solo widgets de Flet: sin SQL ni reglas.
import traceback

import flet as ft

from errores import ErrorApp

AZUL, VERDE, NARANJA, ROJO = "#0288D1", "#388E3C", "#F57C00", "#D32F2F"

# Flet 1.x cambió algunos nombres (ElevatedButton -> Button, icons -> Icons).
# Se resuelven aquí una sola vez para que las pantallas no tengan que preocuparse.
Icons = getattr(ft, "Icons", None) or ft.icons
_Boton = getattr(ft, "Button", None) or ft.ElevatedButton


def degradado(contenido, colores=(AZUL, VERDE), padding=20):
    # fondo azul -> verde que usan casi todas las pantallas
    return ft.Container(
        expand=True,
        padding=padding,
        gradient=ft.LinearGradient(begin=ft.Alignment(0, -1), end=ft.Alignment(0, 1), colors=list(colores)),
        content=contenido,
    )


def columna(controles, centrado_vertical=False):
    return ft.Column(
        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        alignment=ft.MainAxisAlignment.CENTER if centrado_vertical else ft.MainAxisAlignment.START,
        expand=True,
        scroll=ft.ScrollMode.AUTO,
        controls=controles,
    )


def boton(texto, color, on_click, ancho=280):
    return _Boton(content=ft.Text(texto, color="white"), bgcolor=color, width=ancho, on_click=on_click)


def enlace(texto, on_click):
    return ft.TextButton(texto, on_click=on_click, style=ft.ButtonStyle(color="white"))


def barra_superior(page, titulo, color, volver=None):
    # `volver` es una función sin argumentos; si no se pasa, la barra no lleva flecha
    page.appbar = ft.AppBar(
        title=ft.Text(titulo, color="white"),
        bgcolor=color,
        leading=ft.IconButton(Icons.ARROW_BACK, icon_color="white", on_click=lambda e: volver())
        if volver else None,
    )


def opcion(clave, texto=None):
    # opción de una lista desplegable: `clave` es lo que se guarda, `texto` lo que se ve
    clase = getattr(ft, "DropdownOption", None) or ft.dropdown.Option
    return clase(key=clave, text=texto or clave)


def abrir_dialogo(page, dialogo):
    # sirve para AlertDialog y DatePicker
    if hasattr(page, "show_dialog"):  # Flet 1.x
        page.show_dialog(dialogo)
    else:
        if dialogo not in page.overlay:
            page.overlay.append(dialogo)
        dialogo.open = True
        page.update()


def cerrar_dialogo(page, dialogo):
    if hasattr(page, "pop_dialog"):
        page.pop_dialog()
    else:
        dialogo.open = False
        page.update()


def borde(widget, color):
    # recuadro blanco con una franja de color a la izquierda
    return ft.Container(content=widget, border=ft.Border(left=ft.BorderSide(3, color)),
                        bgcolor="white", border_radius=6, padding=8)


def mensaje_de_error(error: Exception) -> str:
    # Los ErrorApp traen un mensaje pensado para el usuario. Cualquier otra
    # excepción es un fallo del programa: se imprime en la consola y se muestra algo genérico.
    if isinstance(error, ErrorApp):
        return str(error)
    traceback.print_exc()
    return "Ocurrió un error inesperado. Revisa la consola."
