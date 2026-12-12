FROM python:3.12-slim AS base

WORKDIR /srv

# Primero las librerías: así Docker no las reinstala al cambiar el código
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app ./app


# Imagen solo para correr las pruebas
FROM base AS pruebas
RUN pip install --no-cache-dir pytest==9.2.0 httpx==0.29.0
COPY pytest.ini .
COPY tests ./tests
COPY tests_integracion ./tests_integracion
CMD ["pytest", "-v"]


# Imagen del sistema (sin herramientas de prueba)
FROM base AS produccion
# No se ejecuta como administrador
RUN useradd --create-home appuser
USER appuser

EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
