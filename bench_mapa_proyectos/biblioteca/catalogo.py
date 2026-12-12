"""Catalogo de libros."""
from typing import Dict, Iterable, List

from modelos import Libro
from validaciones import validar_anio, validar_copias, validar_texto


class Catalogo:
    def __init__(self):
        self.libros: Dict[str, Libro] = {}

    def agregar_libro(self, libro: Libro) -> Libro:
        libro.titulo = validar_texto(libro.titulo, "titulo")
        libro.autor = validar_texto(libro.autor, "autor")
        libro.anio = validar_anio(libro.anio)
        libro.copias = validar_copias(libro.copias)
        if libro.isbn in self.libros:
            self.libros[libro.isbn].copias += libro.copias
            return self.libros[libro.isbn]
        self.libros[libro.isbn] = libro
        return libro

    def quitar_libro(self, isbn: str) -> bool:
        return self.libros.pop(isbn, None) is not None

    def obtener(self, isbn: str) -> Libro:
        if isbn not in self.libros:
            raise KeyError("no existe el libro %s" % isbn)
        return self.libros[isbn]

    def buscar_por_titulo(self, texto: str) -> List[Libro]:
        t = texto.lower().strip()
        return [l for l in self.libros.values() if t in l.titulo.lower()]

    def buscar_por_autor(self, autor: str) -> List[Libro]:
        a = autor.lower().strip()
        return sorted((l for l in self.libros.values() if a in l.autor.lower()), key=lambda l: (l.anio, l.titulo))

    def con_etiqueta(self, etiqueta: str) -> List[Libro]:
        return [l for l in self.libros.values() if etiqueta in l.etiquetas]

    def copias_prestadas(self, isbn: str, prestamos: Iterable) -> int:
        return sum(1 for p in prestamos if p.isbn == isbn and p.esta_activo())

    def disponibles(self, isbn: str, prestamos: Iterable) -> int:
        return self.obtener(isbn).copias - self.copias_prestadas(isbn, prestamos)

    def total_libros(self) -> int:
        return sum(l.copias for l in self.libros.values())
