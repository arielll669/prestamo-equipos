# Caso de uso: el encargado añade un equipo nuevo.
from collections.abc import Callable

from app.dominio.entidades import Equipo
from app.dominio.excepciones import EquipoDuplicado, SolicitudInvalida
from app.dominio.repositorios import UnidadTrabajo


class RegistrarEquipo:
    def __init__(self, nueva_unidad: Callable[[], UnidadTrabajo]):
        self._nueva_unidad = nueva_unidad

    def ejecutar(self, codigo: str, nombre: str, total: int) -> Equipo:
        codigo, nombre = codigo.strip().upper(), nombre.strip()
        if not codigo or not nombre or total <= 0:
            raise SolicitudInvalida("Código, nombre y una cantidad mayor que cero")

        with self._nueva_unidad() as unidad:
            if unidad.equipos.bloquear([codigo]):
                raise EquipoDuplicado(f"Ya existe el equipo {codigo}")
            return unidad.equipos.agregar(codigo, nombre, total)
