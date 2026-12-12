# Reglas del préstamo. Patrón Strategy: cada regla es una pieza intercambiable.
#
# SOLID - S: cada clase revisa una sola condición.
# SOLID - O: para añadir una regla se crea otra clase; las demás no se tocan.
# SOLID - L: todas cumplen el mismo contrato, así que se usan sin distinguirlas.
from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime

from app.dominio.entidades import Equipo, Item, Prestamo, Usuario
from app.dominio.excepciones import (
    LimiteSuperado,
    PrestamoAtrasado,
    SinDisponibilidad,
    SolicitudInvalida,
)


@dataclass(frozen=True)
class Solicitud:
    """Todo lo que una regla necesita para decidir."""

    usuario: Usuario
    items: tuple[Item, ...]
    equipos: dict[str, Equipo]  # los equipos pedidos, por código
    pendientes: list[Prestamo]  # préstamos sin devolver del usuario
    ahora: datetime


class ReglaPrestamo(ABC):
    @abstractmethod
    def validar(self, solicitud: Solicitud) -> None:
        """No devuelve nada; si no se cumple, lanza un ErrorDominio."""


class PedidoBienFormado(ReglaPrestamo):
    def validar(self, solicitud: Solicitud) -> None:
        codigos = [item.codigo for item in solicitud.items]
        if not codigos:
            raise SolicitudInvalida("Debe pedir al menos un equipo")
        if len(codigos) != len(set(codigos)):
            raise SolicitudInvalida("Hay equipos repetidos en el pedido")
        if any(item.cantidad <= 0 for item in solicitud.items):
            raise SolicitudInvalida("La cantidad debe ser mayor que cero")


class SinAtrasos(ReglaPrestamo):
    def validar(self, solicitud: Solicitud) -> None:
        if any(p.atrasado(solicitud.ahora) for p in solicitud.pendientes):
            raise PrestamoAtrasado("Tiene un préstamo atrasado; debe devolverlo primero")


class LimiteDeEquipos(ReglaPrestamo):
    def __init__(self, maximo: int = 3):
        self.maximo = maximo

    def validar(self, solicitud: Solicitud) -> None:
        en_uso = sum(p.unidades for p in solicitud.pendientes)
        pedidas = sum(item.cantidad for item in solicitud.items)
        if en_uso + pedidas > self.maximo:
            raise LimiteSuperado(
                f"Máximo {self.maximo} equipos: ya tiene {en_uso} y pide {pedidas}"
            )


class HayDisponibles(ReglaPrestamo):
    def validar(self, solicitud: Solicitud) -> None:
        for item in solicitud.items:
            equipo = solicitud.equipos[item.codigo]
            if item.cantidad > equipo.disponibles:
                raise SinDisponibilidad(
                    f"{equipo.nombre}: quedan {equipo.disponibles}, pide {item.cantidad}"
                )


def reglas_por_defecto() -> list[ReglaPrestamo]:
    return [PedidoBienFormado(), SinAtrasos(), LimiteDeEquipos(), HayDisponibles()]
