"""Modelos de datos de la biblioteca."""
from dataclasses import dataclass, field, asdict
from datetime import date
from typing import Optional

from fechas import dias_entre

TIPOS_SOCIO = ("estudiante", "docente", "publico")


@dataclass
class Libro:
    isbn: str
    titulo: str
    autor: str
    anio: int
    copias: int = 1
    etiquetas: list = field(default_factory=list)

    def a_dict(self) -> dict:
        return asdict(self)

    @staticmethod
    def de_dict(d: dict) -> "Libro":
        return Libro(d["isbn"], d["titulo"], d["autor"], int(d["anio"]), int(d.get("copias", 1)), list(d.get("etiquetas", [])))


@dataclass
class Socio:
    id: int
    nombre: str
    email: str
    tipo: str = "estudiante"
    activo: bool = True

    def a_dict(self) -> dict:
        return asdict(self)

    @staticmethod
    def de_dict(d: dict) -> "Socio":
        return Socio(int(d["id"]), d["nombre"], d["email"], d.get("tipo", "estudiante"), bool(d.get("activo", True)))


@dataclass
class Prestamo:
    id: int
    isbn: str
    socio_id: int
    fecha: date
    vence: date
    devuelto: Optional[date] = None

    def esta_activo(self) -> bool:
        return self.devuelto is None

    def esta_vencido(self, hoy: date) -> bool:
        return self.esta_activo() and hoy > self.vence

    def dias_retraso(self, hoy: date) -> int:
        fin = self.devuelto or hoy
        return max(0, dias_entre(self.vence, fin))

    def a_dict(self) -> dict:
        d = asdict(self)
        d["fecha"] = self.fecha.isoformat()
        d["vence"] = self.vence.isoformat()
        d["devuelto"] = self.devuelto.isoformat() if self.devuelto else None
        return d

    @staticmethod
    def de_dict(d: dict) -> "Prestamo":
        return Prestamo(int(d["id"]), d["isbn"], int(d["socio_id"]), date.fromisoformat(d["fecha"]), date.fromisoformat(d["vence"]),
                        date.fromisoformat(d["devuelto"]) if d.get("devuelto") else None)
