# Contratos para guardar y leer datos. El dominio dice QUÉ necesita;
# la infraestructura decide CÓMO (PostgreSQL o memoria). Patrón Repository.
#
# SOLID - I: interfaces pequeñas. Quien solo consulta no ve métodos para modificar.
# SOLID - D: los casos de uso dependen de estos contratos, no de una base concreta.
from abc import ABC, abstractmethod
from datetime import datetime

from app.dominio.entidades import Equipo, Item, Prestamo, Usuario


class LectorEquipos(ABC):
    @abstractmethod
    def listar(self) -> list[Equipo]: ...


class InventarioEquipos(ABC):
    @abstractmethod
    def bloquear(self, codigos: list[str]) -> list[Equipo]:
        """Trae los equipos y los reserva hasta terminar la transacción."""

    @abstractmethod
    def cambiar_disponibles(self, codigo: str, diferencia: int) -> None: ...

    @abstractmethod
    def agregar(self, codigo: str, nombre: str, total: int) -> Equipo: ...


class BloqueoUsuarios(ABC):
    @abstractmethod
    def bloquear(self, usuario_id: int) -> Usuario | None:
        """Evita que el mismo usuario haga dos pedidos a la vez."""


class LectorPrestamos(ABC):
    @abstractmethod
    def listar(self, usuario_id: int | None = None) -> list[Prestamo]:
        """Sin usuario devuelve todos."""


class RegistroPrestamos(ABC):
    @abstractmethod
    def pendientes_de(self, usuario_id: int) -> list[Prestamo]: ...

    @abstractmethod
    def bloquear(self, prestamo_id: int) -> Prestamo | None: ...

    @abstractmethod
    def crear(
        self,
        usuario_id: int,
        items: tuple[Item, ...],
        fecha_prestamo: datetime,
        fecha_limite: datetime,
    ) -> Prestamo: ...

    @abstractmethod
    def marcar_devuelto(self, prestamo_id: int, fecha: datetime) -> Prestamo: ...


class UnidadTrabajo(ABC):
    """Patrón Unit of Work: todo lo que pasa dentro del `with` se guarda junto,
    o no se guarda nada."""

    usuarios: BloqueoUsuarios
    equipos: InventarioEquipos
    prestamos: RegistroPrestamos

    @abstractmethod
    def __enter__(self) -> "UnidadTrabajo": ...

    @abstractmethod
    def __exit__(self, tipo, error, traza) -> None:
        """Confirma si todo salió bien; deshace si hubo una excepción."""
