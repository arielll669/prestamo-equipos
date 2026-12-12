# Casos de uso de solo lectura.
# SOLID - I: piden únicamente la interfaz de lectura; no pueden modificar nada.
from app.dominio.entidades import Equipo, Prestamo
from app.dominio.repositorios import LectorEquipos, LectorPrestamos


class ConsultarEquipos:
    def __init__(self, lector: LectorEquipos):
        self._lector = lector

    def ejecutar(self) -> list[Equipo]:
        return self._lector.listar()


class ConsultarPrestamos:
    def __init__(self, lector: LectorPrestamos):
        self._lector = lector

    def ejecutar(self, usuario_id: int | None = None) -> list[Prestamo]:
        return self._lector.listar(usuario_id)
