"""Validaciones de datos de entrada. Todas lanzan ValueError con un mensaje claro."""
import re
from datetime import date

_EMAIL_RE = re.compile(r"^[\w.+-]+@[\w-]+(\.[\w-]+)+$")


def validar_texto(valor: str, campo: str, minimo: int = 1, maximo: int = 200) -> str:
    v = (valor or "").strip()
    if len(v) < minimo:
        raise ValueError("%s: no puede estar vacio" % campo)
    if len(v) > maximo:
        raise ValueError("%s: maximo %d caracteres" % (campo, maximo))
    return v


def validar_email(email: str) -> str:
    e = (email or "").strip().lower()
    if not _EMAIL_RE.match(e):
        raise ValueError("email no valido: %r" % email)
    return e


def validar_anio(anio: int) -> int:
    a = int(anio)
    if a < 1450 or a > date.today().year + 1:
        raise ValueError("anio fuera de rango: %d" % a)
    return a


def validar_copias(copias: int) -> int:
    c = int(copias)
    if c < 0 or c > 500:
        raise ValueError("copias fuera de rango: %d" % c)
    return c
