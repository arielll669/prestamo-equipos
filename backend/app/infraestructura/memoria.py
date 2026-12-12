# Los mismos contratos que usará PostgreSQL, pero guardando en memoria.
# Sirve para probar las reglas sin base de datos.
#
# SOLID - L: reemplaza a la base real y los casos de uso no notan la diferencia.
from dataclasses import replace
from datetime import datetime

from app.dominio.entidades import Equipo, Item, Prestamo, Usuario
from app.dominio.repositorios import (
    BloqueoUsuarios,
    InventarioEquipos,
    LectorEquipos,
    LectorPrestamos,
    RegistroPrestamos,
    UnidadTrabajo,
)


class UsuariosMemoria(BloqueoUsuarios):
    def __init__(self, usuarios: list[Usuario]):
        self.datos = {u.id: u for u in usuarios}

    def bloquear(self, usuario_id: int) -> Usuario | None:
        return self.datos.get(usuario_id)


class EquiposMemoria(LectorEquipos, InventarioEquipos):
    def __init__(self, equipos: list[Equipo]):
        self.datos = {e.codigo: e for e in equipos}

    def listar(self) -> list[Equipo]:
        return list(self.datos.values())

    def bloquear(self, codigos: list[str]) -> list[Equipo]:
        return [self.datos[c] for c in codigos if c in self.datos]

    def cambiar_disponibles(self, codigo: str, diferencia: int) -> None:
        equipo = self.datos[codigo]
        self.datos[codigo] = replace(equipo, disponibles=equipo.disponibles + diferencia)

    def agregar(self, codigo: str, nombre: str, total: int) -> Equipo:
        equipo = Equipo(len(self.datos) + 1, codigo, nombre, total, total)
        self.datos[codigo] = equipo
        return equipo


class PrestamosMemoria(LectorPrestamos, RegistroPrestamos):
    def __init__(self):
        self.datos: dict[int, Prestamo] = {}

    def listar(self, usuario_id: int | None = None) -> list[Prestamo]:
        return [p for p in self.datos.values() if usuario_id in (None, p.usuario_id)]

    def pendientes_de(self, usuario_id: int) -> list[Prestamo]:
        return [p for p in self.listar(usuario_id) if p.pendiente]

    def bloquear(self, prestamo_id: int) -> Prestamo | None:
        return self.datos.get(prestamo_id)

    def crear(
        self,
        usuario_id: int,
        items: tuple[Item, ...],
        fecha_prestamo: datetime,
        fecha_limite: datetime,
    ) -> Prestamo:
        nuevo_id = len(self.datos) + 1
        prestamo = Prestamo(nuevo_id, usuario_id, items, fecha_prestamo, fecha_limite)
        self.datos[nuevo_id] = prestamo
        return prestamo

    def marcar_devuelto(self, prestamo_id: int, fecha: datetime) -> Prestamo:
        self.datos[prestamo_id] = replace(self.datos[prestamo_id], fecha_devolucion=fecha)
        return self.datos[prestamo_id]


class UnidadMemoria(UnidadTrabajo):
    def __init__(self, usuarios: UsuariosMemoria, equipos: EquiposMemoria, prestamos: PrestamosMemoria):
        self.usuarios = usuarios
        self.equipos = equipos
        self.prestamos = prestamos

    def __enter__(self) -> "UnidadMemoria":
        # Foto de los datos para poder volver atrás
        self._copia = (dict(self.equipos.datos), dict(self.prestamos.datos))
        return self

    def __exit__(self, tipo, error, traza) -> None:
        if tipo is not None:
            equipos, prestamos = self._copia
            self.equipos.datos = equipos
            self.prestamos.datos = prestamos
