"""Prestamos y devoluciones."""
from datetime import date
from typing import List, Optional

from catalogo import Catalogo
from fechas import sumar_dias
from modelos import Prestamo
from socios import RegistroSocios

DIAS_PRESTAMO = 14
MULTA_DIARIA = 0.5


def calcular_multa(dias_retraso: int) -> float:
    """Multa en dolares por los dias de retraso."""
    if dias_retraso <= 0:
        return 0.0
    return round(dias_retraso * MULTA_DIARIA, 2)


class GestorPrestamos:
    def __init__(self, catalogo: Catalogo, socios: RegistroSocios):
        self.catalogo = catalogo
        self.socios = socios
        self.prestamos: List[Prestamo] = []
        self._siguiente = 1

    def prestar(self, isbn: str, socio_id: int, hoy: date) -> Prestamo:
        socio = self.socios.obtener(socio_id)
        if not socio.activo:
            raise ValueError("el socio %s esta dado de baja" % socio.nombre)
        if self.catalogo.disponibles(isbn, self.prestamos) <= 0:
            raise ValueError("no quedan copias disponibles de %s" % isbn)
        p = Prestamo(self._siguiente, isbn, socio_id, hoy, sumar_dias(hoy, DIAS_PRESTAMO))
        self.prestamos.append(p)
        self._siguiente += 1
        return p

    def devolver(self, prestamo_id: int, hoy: date) -> float:
        """Marca el prestamo como devuelto y devuelve la multa a pagar."""
        p = self.obtener(prestamo_id)
        if not p.esta_activo():
            raise ValueError("el prestamo %d ya fue devuelto" % prestamo_id)
        p.devuelto = hoy
        return calcular_multa(p.dias_retraso(hoy))

    def cargar_prestamo(self, p: Prestamo) -> None:
        self.prestamos.append(p)
        self._siguiente = max(self._siguiente, p.id + 1)

    def obtener(self, prestamo_id: int) -> Prestamo:
        for p in self.prestamos:
            if p.id == prestamo_id:
                return p
        raise KeyError("no existe el prestamo %d" % prestamo_id)

    def activos(self) -> List[Prestamo]:
        return [p for p in self.prestamos if p.esta_activo()]

    def de_socio(self, socio_id: int, solo_activos: bool = True) -> List[Prestamo]:
        return [p for p in self.prestamos if p.socio_id == socio_id and (p.esta_activo() or not solo_activos)]

    def vencidos(self, hoy: date) -> List[Prestamo]:
        return [p for p in self.prestamos if p.esta_vencido(hoy)]

    def renovar(self, prestamo_id: int, hoy: date) -> Optional[Prestamo]:
        p = self.obtener(prestamo_id)
        if p.esta_vencido(hoy):
            return None
        p.vence = sumar_dias(p.vence, DIAS_PRESTAMO)
        return p
