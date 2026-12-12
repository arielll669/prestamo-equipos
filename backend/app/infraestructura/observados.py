# Envuelven los casos de uso para medirlos sin tocarlos. Patrón Decorator.
#
# SOLID - O: se añade observabilidad sin modificar el código que ya funcionaba.
# SOLID - L: tienen el mismo método `ejecutar`, así que reemplazan al original.
import logging
import time
from contextlib import contextmanager

from opentelemetry import metrics, trace

from app.dominio.excepciones import ErrorDominio

registro = logging.getLogger("prestamos")
trazador = trace.get_tracer("prestamos")
medidor = metrics.get_meter("prestamos")

operaciones = medidor.create_counter(
    "operaciones", description="Operaciones del negocio por resultado"
)
duracion = medidor.create_histogram(
    "operacion.duracion",
    unit="s",
    # Cortes en segundos, para calcular percentiles
    explicit_bucket_boundaries_advisory=[0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1, 2.5, 5],
)


@contextmanager
def medir(operacion: str):
    """Crea un span, cronometra y cuenta cómo terminó la operación."""
    inicio = time.perf_counter()
    resultado, motivo = "ok", ""

    with trazador.start_as_current_span(
        operacion, record_exception=False, set_status_on_exception=False
    ) as span:
        try:
            yield span
        except ErrorDominio as error:
            # Un rechazo es parte normal del negocio, no un fallo del sistema
            resultado, motivo = "rechazado", type(error).__name__
            raise
        except Exception as error:
            resultado, motivo = "error", type(error).__name__
            span.record_exception(error)
            span.set_status(trace.Status(trace.StatusCode.ERROR))
            raise
        finally:
            span.set_attribute("resultado", resultado)
            etiquetas = {"operacion": operacion, "resultado": resultado}
            operaciones.add(1, {**etiquetas, "motivo": motivo})
            duracion.record(time.perf_counter() - inicio, etiquetas)


class IniciarSesionObservado:
    def __init__(self, caso):
        self._caso = caso

    def ejecutar(self, nombre_usuario: str, clave: str):
        with medir("iniciar_sesion"):
            usuario, token = self._caso.ejecutar(nombre_usuario, clave)
            # Nunca se registran claves ni tokens
            registro.info("Sesión iniciada", extra={"usuario": usuario.usuario, "rol": usuario.rol})
            return usuario, token


class SolicitarPrestamoObservado:
    def __init__(self, caso):
        self._caso = caso

    def ejecutar(self, usuario_id: int, items):
        with medir("solicitar_prestamo") as span:
            pedido = ", ".join(f"{i.cantidad} {i.codigo}" for i in items)
            span.set_attribute("usuario.id", usuario_id)
            span.set_attribute("pedido", pedido)

            prestamo = self._caso.ejecutar(usuario_id, items)

            span.set_attribute("prestamo.id", prestamo.id)
            registro.info(
                "Préstamo creado",
                extra={"prestamo_id": prestamo.id, "usuario_id": usuario_id, "pedido": pedido},
            )
            return prestamo


class DevolverPrestamoObservado:
    def __init__(self, caso):
        self._caso = caso

    def ejecutar(self, prestamo_id: int):
        with medir("devolver_prestamo") as span:
            span.set_attribute("prestamo.id", prestamo_id)
            prestamo = self._caso.ejecutar(prestamo_id)
            registro.info(
                "Préstamo devuelto",
                extra={"prestamo_id": prestamo.id, "usuario_id": prestamo.usuario_id},
            )
            return prestamo
