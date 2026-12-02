# VISTA: formulario de visita. Es el mismo formulario para registrar y para editar:
# si recibe id_visita se abre en modo edición con los datos ya cargados.
#
# Ruta al pulsar "Guardar visita" (visita nueva, solo agrónomos):
#   visita_view.guardar()
#     -> visita_controller.registrar_visita()    valida, decide el estado, usa empresa/agrónomo de la sesión
#     -> visita_model.registrar_completa()       cliente + finca + lote + visita + hallazgos (una transacción)
#     -> MySQL
# Ruta al abrir una visita para editar:
#   visita_view.mostrar(id_visita) -> visita_controller.obtener_para_editar() -> visita_model.obtener() -> MySQL
# Ruta al pulsar "Guardar cambios":
#   visita_view.guardar()
#     -> visita_controller.actualizar_visita()   mismas validaciones + comprueba permiso
#     -> visita_model.actualizar_completa()      UPDATE de la visita y reemplazo de hallazgos
#     -> MySQL
import datetime

import flet as ft

from controllers import catalogos, visita_controller
from views import componentes as c


def mostrar(nav, id_visita=None):
    page = nav.page
    editando = id_visita is not None
    page.clean()

    def volver():
        # el agrónomo vuelve al menú; al editar se vuelve al historial (con el mismo filtro)
        if editando:
            nav.historial(nav.filtro_historial)
        else:
            nav.principal()

    c.barra_superior(page, "Editar visita" if editando else "Registro de Visita", c.AZUL, volver=volver)

    previo = {}
    if editando:
        try:
            previo = visita_controller.obtener_para_editar(nav.sesion, id_visita)
        except Exception as ex:
            page.add(c.degradado(c.columna([
                ft.Text(c.mensaje_de_error(ex), color="white", size=16),
                c.boton("Volver al historial", c.VERDE, lambda e: volver()),
            ], centrado_vertical=True)))
            page.update()
            return

    # ---- cliente y lote
    campo_cliente = ft.TextField(label="Cliente", hint_text="Nombre del cliente", width=350,
                                 value=previo.get("cliente", ""))
    campo_telefono = ft.TextField(label="WhatsApp del cliente", width=350,
                                  input_filter=ft.NumbersOnlyInputFilter(), value=previo.get("telefono", ""))
    campo_finca = ft.TextField(label="Finca o lote", width=350, value=previo.get("finca", ""))
    campo_zona = ft.TextField(label="Zona / vereda", width=350, value=previo.get("zona", ""))
    campo_cultivo = ft.Dropdown(label="Cultivo", width=350, value=previo.get("cultivo"), options=[
        c.opcion(x) for x in [*catalogos.CULTIVOS, catalogos.OPCION_OTRO_CULTIVO]])
    campo_cultivo_otro = ft.TextField(label="Otro cultivo (si elegiste 'Otro')", width=350,
                                      value=previo.get("cultivo_otro", ""))
    campo_variedad = ft.TextField(label="Variedad del cultivo", width=350, value=previo.get("variedad", ""))
    campo_area = ft.TextField(label="Área en hectáreas", width=350, value=previo.get("area", ""))

    # ---- datos de la visita
    campo_observaciones = ft.TextField(label="Observaciones en campo", width=350, multiline=True,
                                       max_lines=4, value=previo.get("observaciones", ""))
    campo_costo = ft.TextField(label="Costo de la asistencia", width=350, value=previo.get("costo", ""))

    # Las fechas se guardan en este diccionario porque el DatePicker las entrega por evento
    fechas = {"visita": previo.get("fecha_visita") or datetime.datetime.now(), "proxima": None}
    if previo.get("proxima_visita"):
        # de la base llega un date; el resto del formulario trabaja con datetime
        fechas["proxima"] = datetime.datetime.combine(previo["proxima_visita"], datetime.time())

    texto_fecha = ft.Text(f"📅 {fechas['visita']:%d/%m/%Y}", size=14, color="black")
    texto_proxima = ft.Text(
        f"🔔 {fechas['proxima']:%d/%m/%Y}" if fechas["proxima"] else "Sin próxima visita programada",
        size=14, color="black" if fechas["proxima"] else "grey")

    def on_fecha(e):
        if e.control.value:
            fechas["visita"] = e.control.value
            texto_fecha.value = f"📅 {e.control.value:%d/%m/%Y}"
            page.update()

    def on_proxima(e):
        if e.control.value:
            fechas["proxima"] = e.control.value
            texto_proxima.value = f"🔔 {e.control.value:%d/%m/%Y}"
            texto_proxima.color = "black"
            page.update()

    dp = ft.DatePicker(on_change=on_fecha, first_date=datetime.datetime(2020, 1, 1),
                       last_date=datetime.datetime(2030, 12, 31))
    dp2 = ft.DatePicker(on_change=on_proxima, first_date=datetime.datetime(2020, 1, 1),
                        last_date=datetime.datetime(2030, 12, 31))

    # ---- hallazgos: una visita puede tener varios (relación 1:N con hallazgos_visita)
    filas = []  # un diccionario de controles por hallazgo
    columna_hallazgos = ft.Column(spacing=10)

    def agregar_hallazgo(valores=None):
        v = valores or {}
        nombre = ft.Dropdown(label="Hallazgo (de la lista)", width=330, value=v.get("nombre"), options=[
            c.opcion(n, f"{n} · {catalogos.TIPOS_HALLAZGO[t]}")
            for n, t in catalogos.CATALOGO_HALLAZGOS.items()])
        otro = ft.TextField(label="O escribe otro hallazgo", width=330, value=v.get("otro") or "")
        tipo = ft.Dropdown(label="Tipo del 'otro' hallazgo", width=330,
                           value=v.get("tipo") if v.get("otro") else None,
                           options=[c.opcion(k, t) for k, t in catalogos.TIPOS_HALLAZGO.items()])
        severidad = ft.Dropdown(label="Severidad", width=330, value=v.get("severidad") or "MEDIO",
                                options=[c.opcion(k, t) for k, t in catalogos.SEVERIDADES.items()])
        recomendacion = ft.TextField(label="Recomendación / tratamiento", width=330, multiline=True,
                                     max_lines=5, value=v.get("recomendacion") or "")
        fila = {"nombre": nombre, "otro": otro, "tipo": tipo, "severidad": severidad,
                "recomendacion": recomendacion}

        def quitar(e):
            filas.remove(fila)
            columna_hallazgos.controls.remove(tarjeta)
            page.update()

        tarjeta = ft.Container(
            bgcolor="white", border_radius=6, padding=8,
            border=ft.Border(left=ft.BorderSide(3, c.NARANJA)),
            content=ft.Column([nombre, otro, tipo, severidad, recomendacion,
                               ft.TextButton("Quitar este hallazgo", on_click=quitar,
                                             style=ft.ButtonStyle(color="red"))]),
        )
        filas.append(fila)
        columna_hallazgos.controls.append(tarjeta)

    def nueva_fila(e):
        agregar_hallazgo()
        page.update()

    # al editar se cargan los hallazgos guardados; si no hay ninguno, queda una fila vacía
    for h in previo.get("hallazgos", []):
        agregar_hallazgo(h)
    if not filas:
        agregar_hallazgo()

    mensaje = ft.Text(size=14, weight=ft.FontWeight.BOLD)

    def guardar(e):
        datos = {
            "cliente": campo_cliente.value, "telefono": campo_telefono.value,
            "finca": campo_finca.value, "zona": campo_zona.value,
            "cultivo": campo_cultivo.value, "cultivo_otro": campo_cultivo_otro.value,
            "variedad": campo_variedad.value, "area": campo_area.value,
            "fecha_visita": fechas["visita"], "proxima_visita": fechas["proxima"],
            "observaciones": campo_observaciones.value, "costo": campo_costo.value,
            "hallazgos": [{k: ctrl.value for k, ctrl in f.items()} for f in filas],
        }
        try:
            if editando:
                visita_controller.actualizar_visita(nav.sesion, id_visita, datos)
            else:
                visita_controller.registrar_visita(nav.sesion, datos)
        except Exception as ex:
            mensaje.value = c.mensaje_de_error(ex)
            mensaje.color = "yellow"
            page.update()
            return
        nav.historial(nav.filtro_historial)  # al guardar se muestra el historial con el cambio

    page.add(c.degradado(
        c.columna([
            ft.Text("👤 Cliente y lote", weight=ft.FontWeight.BOLD, color="white", size=16),
            c.borde(campo_cliente, c.AZUL),
            c.borde(campo_telefono, c.VERDE),
            c.borde(campo_finca, "#00897B"),
            c.borde(campo_zona, "#E53935"),
            c.borde(campo_cultivo, c.VERDE),
            c.borde(campo_cultivo_otro, c.NARANJA),
            c.borde(campo_variedad, "#8E24AA"),
            c.borde(campo_area, c.NARANJA),
            ft.Text("🗓️ Visita", weight=ft.FontWeight.BOLD, color="white", size=16),
            c.borde(ft.Column([
                c.boton("Seleccionar fecha", c.VERDE, lambda e: c.abrir_dialogo(page, dp), 330),
                texto_fecha], horizontal_alignment=ft.CrossAxisAlignment.CENTER), c.VERDE),
            c.borde(ft.Column([
                c.boton("Programar próxima visita (opcional)", c.NARANJA,
                        lambda e: c.abrir_dialogo(page, dp2), 330),
                texto_proxima], horizontal_alignment=ft.CrossAxisAlignment.CENTER), c.NARANJA),
            c.borde(campo_observaciones, "#E53935"),
            c.borde(campo_costo, c.NARANJA),
            ft.Text("🐛 Hallazgos (plagas y enfermedades)", weight=ft.FontWeight.BOLD, color="white", size=16),
            columna_hallazgos,
            c.boton("+ Agregar otro hallazgo", "#8E24AA", nueva_fila, 330),
            mensaje,
            c.boton("Guardar cambios" if editando else "Guardar visita", "green", guardar, 220),
        ])
    ))
    page.update()
