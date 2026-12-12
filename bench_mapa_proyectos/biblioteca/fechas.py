"""Utilidades de fechas para la biblioteca (todas las fechas son datetime.date)."""
from datetime import date, datetime, timedelta

FORMATO = "%Y-%m-%d"


def hoy() -> date:
    """Fecha de hoy. Se usa como valor por defecto en varios modulos."""
    return date.today()


def parsear(texto: str) -> date:
    """'2026-12-02' -> date(2026, 12, 2). Lanza ValueError si el formato no es valido."""
    return datetime.strptime(texto.strip(), FORMATO).date()


def formatear(d: date) -> str:
    return d.strftime(FORMATO)


def dias_entre(a: date, b: date) -> int:
    """Dias desde a hasta b (negativo si b es anterior)."""
    return (b - a).days


def sumar_dias(d: date, n: int) -> date:
    return d + timedelta(days=n)


def es_fin_de_semana(d: date) -> bool:
    return d.weekday() >= 5
