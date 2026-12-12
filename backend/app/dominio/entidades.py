# Las "cosas" del negocio. Son inmutables: para cambiarlas se crea una copia.
# SOLID - S: solo describen datos y preguntas sobre ellos mismos.
from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class Usuario:
    id: int
    usuario: str
    nombre: str
    rol: str


@dataclass(frozen=True)
class Equipo:
    id: int
    codigo: str
    nombre: str
    total: int
    disponibles: int


@dataclass(frozen=True)
class Item:
    """Un equipo y cuántas unidades se piden."""

    codigo: str
    cantidad: int


@dataclass(frozen=True)
class Prestamo:
    id: int
    usuario_id: int
    items: tuple[Item, ...]
    fecha_prestamo: datetime
    fecha_limite: datetime
    fecha_devolucion: datetime | None = None

    @property
    def pendiente(self) -> bool:
        return self.fecha_devolucion is None

    def atrasado(self, ahora: datetime) -> bool:
        return self.pendiente and self.fecha_limite < ahora

    @property
    def unidades(self) -> int:
        return sum(item.cantidad for item in self.items)
