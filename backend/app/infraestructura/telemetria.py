# Observabilidad: envía logs, métricas y trazas por OpenTelemetry (OTLP) a Grafana.
# SOLID - S: aquí solo se configura; las reglas del negocio no saben que esto existe.
import json
import logging
import os
import sys
from datetime import datetime

from fastapi import FastAPI
from opentelemetry import metrics, trace
from opentelemetry._logs import set_logger_provider
from opentelemetry.exporter.otlp.proto.http._log_exporter import OTLPLogExporter
from opentelemetry.exporter.otlp.proto.http.metric_exporter import OTLPMetricExporter
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from opentelemetry.instrumentation.logging.handler import LoggingHandler
from opentelemetry.instrumentation.psycopg import PsycopgInstrumentor
from opentelemetry.sdk._logs import LoggerProvider
from opentelemetry.sdk._logs.export import BatchLogRecordProcessor
from opentelemetry.sdk.metrics import MeterProvider
from opentelemetry.sdk.metrics.export import PeriodicExportingMetricReader
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor

# Lo que todo log trae de fábrica; lo demás es el contexto que añadimos
CAMPOS_BASE = set(vars(logging.LogRecord("", 0, "", 0, "", (), None))) | {"message", "taskName"}


class FormatoJson(logging.Formatter):
    """Cada log es una línea JSON: fácil de leer y de filtrar."""

    def format(self, record: logging.LogRecord) -> str:
        entrada = {
            "fecha": datetime.fromtimestamp(record.created).astimezone().isoformat(),
            "nivel": record.levelname,
            "mensaje": record.getMessage(),
        }
        # Con el trace_id se salta del log a su traza
        contexto = trace.get_current_span().get_span_context()
        if contexto.is_valid:
            entrada["trace_id"] = format(contexto.trace_id, "032x")
        entrada.update({k: v for k, v in vars(record).items() if k not in CAMPOS_BASE})
        if record.exc_info:
            entrada["excepcion"] = self.formatException(record.exc_info)
        return json.dumps(entrada, ensure_ascii=False, default=str)


def _registro() -> logging.Logger:
    registro = logging.getLogger("prestamos")
    if not registro.handlers:
        consola = logging.StreamHandler(sys.stdout)
        consola.setFormatter(FormatoJson())
        registro.addHandler(consola)
        registro.setLevel(logging.INFO)
    return registro


def configurar_telemetria(app: FastAPI) -> None:
    registro = _registro()

    # Sin destino configurado (pruebas) solo quedan los logs en consola
    if not os.environ.get("OTEL_EXPORTER_OTLP_ENDPOINT"):
        return

    recurso = Resource.create({"service.name": os.environ.get("OTEL_SERVICE_NAME", "prestamos")})

    # Trazas
    trazas = TracerProvider(resource=recurso)
    trazas.add_span_processor(BatchSpanProcessor(OTLPSpanExporter()))
    trace.set_tracer_provider(trazas)

    # Métricas, cada 5 segundos
    lector = PeriodicExportingMetricReader(OTLPMetricExporter(), export_interval_millis=5000)
    metrics.set_meter_provider(MeterProvider(resource=recurso, metric_readers=[lector]))

    # Logs
    logs = LoggerProvider(resource=recurso)
    logs.add_log_record_processor(BatchLogRecordProcessor(OTLPLogExporter()))
    set_logger_provider(logs)
    registro.addHandler(LoggingHandler(level=logging.INFO, logger_provider=logs))

    # Instrumentación automática: cada petición y cada consulta SQL generan un span.
    # /salud se excluye porque Docker la llama cada pocos segundos.
    FastAPIInstrumentor.instrument_app(app, excluded_urls="salud", exclude_spans=["receive", "send"])
    PsycopgInstrumentor().instrument()
