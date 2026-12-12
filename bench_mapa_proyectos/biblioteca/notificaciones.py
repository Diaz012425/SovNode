"""Textos de avisos para los socios (no envia nada: solo arma el mensaje)."""
from datetime import date

from fechas import dias_entre, formatear
from modelos import Prestamo, Socio


def mensaje_recordatorio(socio: Socio, prestamo: Prestamo, titulo: str, hoy: date) -> str:
    faltan = dias_entre(hoy, prestamo.vence)
    if faltan < 0:
        return "Hola %s: '%s' vencio hace %d dia(s). Por favor devuelvelo." % (socio.nombre, titulo, -faltan)
    if faltan == 0:
        return "Hola %s: '%s' vence HOY." % (socio.nombre, titulo)
    return "Hola %s: '%s' vence el %s (en %d dia(s))." % (socio.nombre, titulo, formatear(prestamo.vence), faltan)


def mensaje_multa(socio: Socio, monto: float) -> str:
    if monto <= 0:
        return "Gracias %s, devolviste a tiempo." % socio.nombre
    return "Hola %s: tienes una multa de $%.2f." % (socio.nombre, monto)
