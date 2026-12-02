# Conversión y formato de datos: texto del formulario <-> tipos de Python.
import datetime
from decimal import Decimal, InvalidOperation

from errores import ErrorValidacion


def texto_o_none(valor) -> str | None:
    texto = (valor or "").strip()
    return texto or None


def a_fecha(valor) -> datetime.date | None:
    """El DatePicker de Flet entrega datetime; la base trabaja con date."""
    if valor is None:
        return None
    if isinstance(valor, datetime.datetime):
        return valor.date()
    return valor


def parsear_costo(texto) -> Decimal | None:
    """'$80.000' o '80000,50' -> Decimal. El punto es separador de miles."""
    limpio = (texto or "").replace("$", "").replace(" ", "").replace(".", "").replace(",", ".")
    if not limpio:
        return None
    try:
        valor = Decimal(limpio)
    except InvalidOperation:
        raise ErrorValidacion("El costo debe ser un número (ej. 80000).")
    if valor < 0 or valor >= Decimal("100000000"):
        raise ErrorValidacion("El costo está fuera del rango permitido.")
    return valor


def parsear_area(texto) -> Decimal | None:
    """'2,5' o '2.5' hectáreas -> Decimal."""
    limpio = (texto or "").replace(" ", "").replace(",", ".")
    if not limpio:
        return None
    try:
        valor = Decimal(limpio)
    except InvalidOperation:
        raise ErrorValidacion("El área debe ser un número (ej. 2.5).")
    if valor <= 0 or valor >= Decimal("1000000"):
        raise ErrorValidacion("El área debe ser mayor que cero.")
    return valor


def formatear_fecha(valor) -> str:
    return valor.strftime("%d/%m/%Y") if valor else "—"


def formatear_moneda(valor) -> str:
    if valor is None:
        return "—"
    return "$" + f"{int(valor):,}".replace(",", ".")
