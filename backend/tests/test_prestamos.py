import pytest

from app.aplicacion.consultas import ConsultarPrestamos
from app.aplicacion.registrar_equipo import RegistrarEquipo
from app.aplicacion.solicitar_prestamo import SolicitarPrestamo
from app.dominio.entidades import Item
from app.dominio.excepciones import (
    Conflicto,
    EquipoDuplicado,
    LimiteSuperado,
    NoEncontrado,
    PrestamoAtrasado,
    PrestamoYaDevuelto,
    SinDisponibilidad,
    SolicitudInvalida,
)
from app.dominio.reglas import ReglaPrestamo, reglas_por_defecto
from tests.conftest import ANA, JUAN


def test_un_prestamo_descuenta_el_inventario(lab, solicitar):
    prestamo = solicitar.ejecutar(ANA, [Item("LAP", 2), Item("PRO", 1)])

    assert prestamo.unidades == 3
    assert lab.disponibles("LAP") == 3
    assert lab.disponibles("PRO") == 0


def test_todo_o_nada_si_falta_un_equipo(lab, solicitar):
    solicitar.ejecutar(JUAN, [Item("PRO", 1)])

    with pytest.raises(SinDisponibilidad):
        solicitar.ejecutar(ANA, [Item("LAP", 1), Item("PRO", 1)])

    assert lab.disponibles("LAP") == 5  # la laptop tampoco se prestó


def test_no_se_pasa_del_limite(solicitar):
    solicitar.ejecutar(ANA, [Item("LAP", 2)])

    with pytest.raises(LimiteSuperado):
        solicitar.ejecutar(ANA, [Item("LAP", 2)])


def test_con_un_atraso_no_hay_prestamo(lab, solicitar):
    solicitar.ejecutar(ANA, [Item("LAP", 1)])
    lab.pasan_dias(8)

    with pytest.raises(PrestamoAtrasado):
        solicitar.ejecutar(ANA, [Item("LAP", 1)])


@pytest.mark.parametrize("items", [[], [Item("LAP", 0)], [Item("LAP", 1), Item("LAP", 1)]])
def test_pedido_mal_formado(solicitar, items):
    with pytest.raises(SolicitudInvalida):
        solicitar.ejecutar(ANA, items)


def test_equipo_que_no_existe(solicitar):
    with pytest.raises(NoEncontrado):
        solicitar.ejecutar(ANA, [Item("XXX", 1)])


def test_devolver_repone_el_inventario(lab, solicitar, devolver):
    prestamo = solicitar.ejecutar(ANA, [Item("PRO", 1)])

    devuelto = devolver.ejecutar(prestamo.id)

    assert not devuelto.pendiente
    assert lab.disponibles("PRO") == 1


def test_no_se_devuelve_dos_veces(lab, solicitar, devolver):
    prestamo = solicitar.ejecutar(ANA, [Item("PRO", 1)])
    devolver.ejecutar(prestamo.id)

    with pytest.raises(PrestamoYaDevuelto):
        devolver.ejecutar(prestamo.id)

    assert lab.disponibles("PRO") == 1


def test_no_se_registra_un_codigo_repetido(lab):
    with pytest.raises(EquipoDuplicado):
        RegistrarEquipo(lab.unidad).ejecutar("lap", "Otra laptop", 1)


def test_cada_estudiante_ve_lo_suyo(lab, solicitar):
    solicitar.ejecutar(ANA, [Item("LAP", 1)])
    solicitar.ejecutar(JUAN, [Item("LAP", 1)])
    consultar = ConsultarPrestamos(lab.prestamos)

    assert len(consultar.ejecutar(ANA)) == 1
    assert len(consultar.ejecutar()) == 2


def test_se_agrega_una_regla_sin_tocar_el_codigo(lab):
    # Demostración de Abierto/Cerrado
    class SinProyectores(ReglaPrestamo):
        def validar(self, solicitud):
            if "PRO" in solicitud.equipos:
                raise Conflicto("Proyectores en mantenimiento")

    reglas = reglas_por_defecto() + [SinProyectores()]
    solicitar = SolicitarPrestamo(lab.unidad, reglas, lab.reloj)

    with pytest.raises(Conflicto):
        solicitar.ejecutar(ANA, [Item("PRO", 1)])
