# Caso de uso: pedir equipos prestados.
# SOLID - S: solo coordina los pasos; las condiciones viven en las reglas.
# SOLID - D: recibe desde fuera la unidad de trabajo, las reglas y el reloj
#            (inyección de dependencias).
from collections.abc import Callable
from datetime import datetime, timedelta

from app.dominio.entidades import Item, Prestamo
from app.dominio.excepciones import NoEncontrado
from app.dominio.reglas import ReglaPrestamo, Solicitud
from app.dominio.repositorios import UnidadTrabajo


def reloj_actual() -> datetime:
    # Hora local (la del contenedor: Ecuador), con su zona horaria
    return datetime.now().astimezone()


class SolicitarPrestamo:
    def __init__(
        self,
        nueva_unidad: Callable[[], UnidadTrabajo],
        reglas: list[ReglaPrestamo],
        reloj: Callable[[], datetime] = reloj_actual,
        dias: int = 7,
    ):
        self._nueva_unidad = nueva_unidad
        self._reglas = reglas
        self._reloj = reloj
        self._dias = dias

    def ejecutar(self, usuario_id: int, items: list[Item]) -> Prestamo:
        ahora = self._reloj()

        with self._nueva_unidad() as unidad:
            usuario = unidad.usuarios.bloquear(usuario_id)
            if usuario is None:
                raise NoEncontrado("El usuario no existe")

            codigos = [item.codigo for item in items]
            equipos = {e.codigo: e for e in unidad.equipos.bloquear(codigos)}
            faltan = sorted(set(codigos) - set(equipos))
            if faltan:
                raise NoEncontrado(f"No existen los equipos: {', '.join(faltan)}")

            solicitud = Solicitud(
                usuario=usuario,
                items=tuple(items),
                equipos=equipos,
                pendientes=unidad.prestamos.pendientes_de(usuario_id),
                ahora=ahora,
            )
            for regla in self._reglas:
                regla.validar(solicitud)

            for item in items:
                unidad.equipos.cambiar_disponibles(item.codigo, -item.cantidad)

            return unidad.prestamos.crear(
                usuario_id, tuple(items), ahora, ahora + timedelta(days=self._dias)
            )
