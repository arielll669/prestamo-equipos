# Datos comunes de las pruebas. No necesitan base de datos.
from datetime import datetime, timedelta, timezone

import pytest

from app.aplicacion.devolver_prestamo import DevolverPrestamo
from app.aplicacion.solicitar_prestamo import SolicitarPrestamo
from app.dominio.entidades import Equipo, Usuario
from app.dominio.reglas import reglas_por_defecto
from app.infraestructura.memoria import (
    EquiposMemoria,
    PrestamosMemoria,
    UnidadMemoria,
    UsuariosMemoria,
)

ANA, JUAN = 1, 2


class Laboratorio:
    def __init__(self):
        self.ahora = datetime(2026, 1, 10, tzinfo=timezone.utc)
        self.usuarios = UsuariosMemoria(
            [Usuario(ANA, "ana", "Ana", "estudiante"), Usuario(JUAN, "juan", "Juan", "estudiante")]
        )
        self.equipos = EquiposMemoria(
            [Equipo(1, "LAP", "Laptop", 5, 5), Equipo(2, "PRO", "Proyector", 1, 1)]
        )
        self.prestamos = PrestamosMemoria()

    def unidad(self):
        return UnidadMemoria(self.usuarios, self.equipos, self.prestamos)

    def reloj(self):
        return self.ahora

    def pasan_dias(self, dias: int):
        self.ahora += timedelta(days=dias)

    def disponibles(self, codigo: str) -> int:
        return self.equipos.datos[codigo].disponibles


@pytest.fixture
def lab():
    return Laboratorio()


@pytest.fixture
def solicitar(lab):
    return SolicitarPrestamo(lab.unidad, reglas_por_defecto(), lab.reloj)


@pytest.fixture
def devolver(lab):
    return DevolverPrestamo(lab.unidad, lab.reloj)
