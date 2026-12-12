"""Registro de socios."""
from typing import Dict, List

from modelos import Socio, TIPOS_SOCIO
from validaciones import validar_email, validar_texto


class RegistroSocios:
    def __init__(self):
        self.socios: Dict[int, Socio] = {}
        self._siguiente = 1

    def agregar(self, nombre: str, email: str, tipo: str = "estudiante") -> Socio:
        if tipo not in TIPOS_SOCIO:
            raise ValueError("tipo de socio no valido: %s" % tipo)
        email = validar_email(email)
        if any(s.email == email for s in self.socios.values()):
            raise ValueError("ya existe un socio con el email %s" % email)
        s = Socio(self._siguiente, validar_texto(nombre, "nombre"), email, tipo)
        self.socios[s.id] = s
        self._siguiente += 1
        return s

    def cargar_socio(self, socio: Socio) -> None:
        self.socios[socio.id] = socio
        self._siguiente = max(self._siguiente, socio.id + 1)

    def obtener(self, socio_id: int) -> Socio:
        if socio_id not in self.socios:
            raise KeyError("no existe el socio %s" % socio_id)
        return self.socios[socio_id]

    def dar_de_baja(self, socio_id: int) -> None:
        self.obtener(socio_id).activo = False

    def listar(self, solo_activos: bool = True) -> List[Socio]:
        return [s for s in self.socios.values() if s.activo or not solo_activos]
