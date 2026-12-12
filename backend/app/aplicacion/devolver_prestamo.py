# Caso de uso: registrar la devolución.
from collections.abc import Callable
from datetime import datetime

from app.aplicacion.solicitar_prestamo import reloj_actual
from app.dominio.entidades import Prestamo
from app.dominio.excepciones import NoEncontrado, PrestamoYaDevuelto
from app.dominio.repositorios import UnidadTrabajo


class DevolverPrestamo:
    def __init__(
        self,
        nueva_unidad: Callable[[], UnidadTrabajo],
        reloj: Callable[[], datetime] = reloj_actual,
    ):
        self._nueva_unidad = nueva_unidad
        self._reloj = reloj

    def ejecutar(self, prestamo_id: int) -> Prestamo:
        with self._nueva_unidad() as unidad:
            prestamo = unidad.prestamos.bloquear(prestamo_id)
            if prestamo is None:
                raise NoEncontrado("El préstamo no existe")
            if not prestamo.pendiente:
                raise PrestamoYaDevuelto("Ese préstamo ya fue devuelto")

            # Los equipos vuelven al inventario
            for item in prestamo.items:
                unidad.equipos.cambiar_disponibles(item.codigo, item.cantidad)

            return unidad.prestamos.marcar_devuelto(prestamo_id, self._reloj())
