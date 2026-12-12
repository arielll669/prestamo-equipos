# Pruebas de ACID contra un PostgreSQL real (una base aparte, solo para pruebas).
import os
import time
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import psycopg
import pytest

from app.aplicacion.devolver_prestamo import DevolverPrestamo
from app.aplicacion.solicitar_prestamo import SolicitarPrestamo
from app.dominio.entidades import Item
from app.dominio.excepciones import (
    ErrorDominio,
    LimiteSuperado,
    PrestamoYaDevuelto,
    SinDisponibilidad,
)
from app.dominio.reglas import ReglaPrestamo, reglas_por_defecto
from app.infraestructura.base_datos import BaseDatos
from app.infraestructura.postgres import LectorPrestamosPostgres, UnidadPostgres


class Pausa(ReglaPrestamo):
    """Alarga la transacción para que las dos peticiones se crucen de verdad."""

    def validar(self, solicitud):
        time.sleep(0.5)


@pytest.fixture(scope="module")
def base():
    base_datos = BaseDatos(os.environ["DATABASE_URL"])
    base_datos.abrir()
    yield base_datos
    base_datos.cerrar()


@pytest.fixture(autouse=True)
def inventario_completo(base):
    # Cada prueba empieza sin préstamos y con todo disponible
    with base.conexion() as conn:
        conn.execute("TRUNCATE prestamos CASCADE")
        conn.execute("UPDATE equipos SET disponibles = total")


def usuario(base, nombre: str) -> int:
    with base.conexion() as conn:
        return conn.execute("SELECT id FROM usuarios WHERE usuario = %s", (nombre,)).fetchone()[0]


def disponibles(base, codigo: str) -> int:
    with base.conexion() as conn:
        return conn.execute("SELECT disponibles FROM equipos WHERE codigo = %s", (codigo,)).fetchone()[0]


def solicitar(base, unidad=UnidadPostgres, extra=()):
    reglas = reglas_por_defecto() + list(extra)
    return SolicitarPrestamo(lambda: unidad(base), reglas)


def a_la_vez(*tareas):
    """Lanza las tareas en el mismo instante y devuelve resultado o error."""
    salida = Barrier(len(tareas))

    def correr(tarea):
        salida.wait()
        try:
            return tarea()
        except ErrorDominio as error:
            return error

    with ThreadPoolExecutor(len(tareas)) as hilos:
        return list(hilos.map(correr, tareas))


# ---------- Atomicidad ----------
def test_atomicidad_un_fallo_a_la_mitad_deshace_todo(base):
    class UnidadConApagon(UnidadPostgres):
        def __enter__(self):
            super().__enter__()

            def apagon(*args):
                raise RuntimeError("Apagón")

            # Falla justo después de descontar el inventario
            self.prestamos.crear = apagon
            return self

    with pytest.raises(RuntimeError):
        solicitar(base, UnidadConApagon).ejecutar(usuario(base, "ana"), [Item("LAP", 2), Item("PRO", 1)])

    assert disponibles(base, "LAP") == 5
    assert disponibles(base, "PRO") == 1
    assert LectorPrestamosPostgres(base).listar() == []


# ---------- Consistencia ----------
def test_consistencia_la_base_rechaza_datos_imposibles(base):
    with pytest.raises(psycopg.errors.CheckViolation):
        with base.conexion() as conn:
            conn.execute("UPDATE equipos SET disponibles = -1 WHERE codigo = 'PRO'")

    assert disponibles(base, "PRO") == 1


# ---------- Aislamiento ----------
def test_aislamiento_dos_piden_el_ultimo_proyector(base):
    pedir = solicitar(base, extra=[Pausa()])
    ana, juan = usuario(base, "ana"), usuario(base, "juan")

    resultados = a_la_vez(
        lambda: pedir.ejecutar(ana, [Item("PRO", 1)]),
        lambda: pedir.ejecutar(juan, [Item("PRO", 1)]),
    )

    assert sum(isinstance(r, SinDisponibilidad) for r in resultados) == 1
    assert len(LectorPrestamosPostgres(base).listar()) == 1
    assert disponibles(base, "PRO") == 0


def test_aislamiento_no_se_salta_el_limite_pidiendo_dos_veces(base):
    pedir = solicitar(base, extra=[Pausa()])
    ana = usuario(base, "ana")

    resultados = a_la_vez(
        lambda: pedir.ejecutar(ana, [Item("LAP", 2)]),
        lambda: pedir.ejecutar(ana, [Item("ARD", 2)]),
    )

    assert sum(isinstance(r, LimiteSuperado) for r in resultados) == 1
    assert len(LectorPrestamosPostgres(base).listar()) == 1


def test_aislamiento_no_se_devuelve_dos_veces(base):
    prestamo = solicitar(base).ejecutar(usuario(base, "ana"), [Item("LAP", 1)])
    devolver = DevolverPrestamo(lambda: UnidadPostgres(base))

    resultados = a_la_vez(
        lambda: devolver.ejecutar(prestamo.id),
        lambda: devolver.ejecutar(prestamo.id),
    )

    assert sum(isinstance(r, PrestamoYaDevuelto) for r in resultados) == 1
    assert disponibles(base, "LAP") == 5


# ---------- Durabilidad ----------
def test_durabilidad_lo_confirmado_se_lee_desde_otra_conexion(base):
    prestamo = solicitar(base).ejecutar(usuario(base, "ana"), [Item("LAP", 1)])

    otra = BaseDatos(os.environ["DATABASE_URL"])
    otra.abrir()
    try:
        guardados = LectorPrestamosPostgres(otra).listar()
    finally:
        otra.cerrar()

    assert [p.id for p in guardados] == [prestamo.id]
