"""Reportes en texto y CSV."""
import csv
import io
from datetime import date
from typing import List

from catalogo import Catalogo
from fechas import formatear
from prestamos import GestorPrestamos, calcular_multa


def resumen_catalogo(catalogo: Catalogo) -> str:
    n = len(catalogo.libros)
    return "%d titulos, %d ejemplares" % (n, catalogo.total_libros())


def libros_de_autor(catalogo: Catalogo, autor: str) -> List[str]:
    return ["%s (%d)" % (l.titulo, l.anio) for l in catalogo.buscar_por_autor(autor)]


def prestamos_vencidos_texto(gestor: GestorPrestamos, hoy: date) -> str:
    filas = []
    for p in gestor.vencidos(hoy):
        socio = gestor.socios.obtener(p.socio_id)
        libro = gestor.catalogo.obtener(p.isbn)
        filas.append("- %s: '%s' vencio el %s (multa hoy: $%.2f)" % (socio.nombre, libro.titulo, formatear(p.vence), calcular_multa(p.dias_retraso(hoy))))
    return "\n".join(filas) if filas else "Sin prestamos vencidos."


def a_csv(filas: List[list], encabezado: List[str]) -> str:
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(encabezado)
    w.writerows(filas)
    return buf.getvalue()
