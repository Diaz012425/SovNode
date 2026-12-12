"""Guardar y cargar la biblioteca en un archivo JSON."""
import json
from typing import Tuple

from catalogo import Catalogo
from modelos import Libro, Prestamo, Socio
from prestamos import GestorPrestamos
from socios import RegistroSocios

VERSION = 1


def guardar(ruta: str, catalogo: Catalogo, socios: RegistroSocios, gestor: GestorPrestamos) -> None:
    datos = {
        "version": VERSION,
        "libros": [l.a_dict() for l in catalogo.libros.values()],
        "socios": [s.a_dict() for s in socios.socios.values()],
        "prestamos": [p.a_dict() for p in gestor.prestamos],
    }
    with open(ruta, "w", encoding="utf-8") as fh:
        json.dump(datos, fh, ensure_ascii=False, indent=1)


def cargar(ruta: str) -> Tuple[Catalogo, RegistroSocios, GestorPrestamos]:
    with open(ruta, encoding="utf-8") as fh:
        datos = json.load(fh)
    cat = Catalogo()
    for d in datos.get("libros", []):
        cat.libros[d["isbn"]] = Libro.de_dict(d)
    soc = RegistroSocios()
    for d in datos.get("socios", []):
        soc.cargar_socio(Socio.de_dict(d))
    ges = GestorPrestamos(cat, soc)
    for d in datos.get("prestamos", []):
        ges.cargar_prestamo(Prestamo.de_dict(d))
    return cat, soc, ges
