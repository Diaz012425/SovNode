"""Biblioteca de ejemplo (para probar y para la demo de la consola)."""
from datetime import date

from catalogo import Catalogo
from modelos import Libro
from prestamos import GestorPrestamos
from socios import RegistroSocios


def crear_biblioteca_ejemplo():
    cat = Catalogo()
    for isbn, t, a, y, c in [
        ("9788437604947", "Cien anos de soledad", "Gabriel Garcia Marquez", 1967, 3),
        ("9788497592208", "El amor en los tiempos del colera", "Gabriel Garcia Marquez", 1985, 1),
        ("9788420412146", "Ficciones", "Jorge Luis Borges", 1944, 2),
        ("9788466331999", "Rayuela", "Julio Cortazar", 1963, 1),
        ("9780307474728", "Pedro Paramo", "Juan Rulfo", 1955, 2),
    ]:
        cat.agregar_libro(Libro(isbn, t, a, y, c))
    soc = RegistroSocios()
    ana = soc.agregar("Ana Ruiz", "ana@correo.com", "estudiante")
    luis = soc.agregar("Luis Pardo", "luis@correo.com", "docente")
    ges = GestorPrestamos(cat, soc)
    ges.prestar("9788437604947", ana.id, date(2026, 11, 1))
    ges.prestar("9788420412146", luis.id, date(2026, 11, 20))
    return cat, soc, ges
