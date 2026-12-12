# Préstamo de equipos de laboratorio

API para gestionar el préstamo y la devolución de equipos de un laboratorio.

**Problema:** cuando los préstamos se anotan a mano se pierden equipos, no se controlan los atrasos y dos personas pueden quedarse esperando el mismo equipo.

## Requisitos funcionales

| # | Requisito | Rol |
|---|---|---|
| RF1 | Iniciar sesión | Estudiante y encargado |
| RF2 | Consultar los equipos disponibles | Estudiante y encargado |
| RF3 | Pedir en préstamo uno o varios equipos | Estudiante |
| RF4 | Consultar préstamos (el estudiante solo los suyos) | Estudiante y encargado |
| RF5 | Registrar una devolución | Encargado |
| RF6 | Registrar equipos nuevos | Encargado |

**Reglas del negocio:** máximo 3 equipos por estudiante, no se presta a quien tiene un atraso, solo se presta lo disponible y el plazo es de 7 días.

## Tecnologías

Python 3.12 · FastAPI · PostgreSQL 17 · JWT y bcrypt · OpenTelemetry · Grafana, Loki, Prometheus y Tempo · Docker Compose

## Cómo ejecutarlo

Solo se necesita Docker Desktop.

```bash
git clone https://github.com/arielll669/prestamo-equipos.git
cd prestamo-equipos
docker compose up -d --build
```

| Servicio | Dirección |
|---|---|
| Swagger UI | http://localhost:8000/docs |
| Estado del sistema | http://localhost:8000/salud |
| Grafana | http://localhost:3000 |

### Usar la API

1. En `POST /sesion` entra con un usuario de prueba: `ana`, `juan`, `pedro` (estudiantes) o `lab` (encargado). Sus claves están en [db/02-datos.sql](db/02-datos.sql).
2. Copia el `token`, pulsa **Authorize** y pégalo.
3. Usa los demás endpoints.

`pedro` tiene un préstamo atrasado a propósito, para probar el bloqueo.

### Apagar

```bash
docker compose down       # conserva los datos
docker compose down -v    # borra los datos y empieza de cero
```

## Endpoints

| Método y ruta | Acceso |
|---|---|
| `POST /sesion` | Público |
| `GET /salud` | Público |
| `GET /equipos` | Con sesión |
| `POST /equipos` | Encargado |
| `POST /prestamos` | Estudiante |
| `GET /prestamos` | Con sesión |
| `POST /prestamos/{id}/devolucion` | Encargado |

## Arquitectura

Capas, con las dependencias apuntando hacia el dominio:

```
backend/app/
├── api/              HTTP: rutas, validación, permisos y errores
├── aplicacion/       casos de uso
├── dominio/          entidades, reglas y contratos
└── infraestructura/  PostgreSQL, seguridad y telemetría
db/                   tablas y datos de prueba
grafana/              panel de observabilidad
demo/                 prueba de concurrencia
```

**Patrones:** Repository, Unit of Work, Strategy, Decorator, inyección de dependencias y Object Pool.

## Principios SOLID

Están señalados con comentarios en el código.

| Principio | Ejemplo |
|---|---|
| Responsabilidad única | Cada regla revisa una sola condición ([reglas.py](backend/app/dominio/reglas.py)) |
| Abierto/cerrado | Se agregan reglas sin modificar el préstamo ([reglas.py](backend/app/dominio/reglas.py)) |
| Sustitución de Liskov | El repositorio en memoria reemplaza al de PostgreSQL ([memoria.py](backend/app/infraestructura/memoria.py)) |
| Segregación de interfaces | Contratos pequeños de lectura y escritura ([repositorios.py](backend/app/dominio/repositorios.py)) |
| Inversión de dependencias | Los casos de uso dependen de contratos ([solicitar_prestamo.py](backend/app/aplicacion/solicitar_prestamo.py)) |

## Transacciones ACID

Implementadas en [postgres.py](backend/app/infraestructura/postgres.py).

| Propiedad | Cómo se garantiza |
|---|---|
| Atomicidad | El préstamo completo se confirma o se deshace en una sola transacción |
| Consistencia | Reglas del dominio y restricciones `CHECK`, `UNIQUE` y `REFERENCES` |
| Aislamiento | `SELECT ... FOR UPDATE` sobre el estudiante, los equipos y el préstamo |
| Durabilidad | PostgreSQL guarda en un volumen de Docker |

## Manejo de excepciones

Se resuelve en un solo lugar ([errores.py](backend/app/api/errores.py)) y todas las respuestas tienen la forma `{"error", "mensaje"}`.

| Código | Caso |
|---|---|
| 400 | Pedido sin sentido |
| 401 | Sin sesión, token inválido o clave incorrecta |
| 403 | Rol sin permiso |
| 404 | Equipo o préstamo inexistente |
| 409 | Sin disponibilidad, límite, atraso o ya devuelto |
| 422 | Tipos de datos incorrectos |
| 500 | Error inesperado |
| 503 | Base de datos no disponible |

## Observabilidad

El backend envía los tres pilares con OpenTelemetry:

- **Logs:** en JSON, con `trace_id` y el contexto de la operación.
- **Métricas:** operaciones por resultado, motivos de rechazo, códigos HTTP y tiempos de respuesta.
- **Trazas:** cada petición, su caso de uso y sus consultas SQL.

El panel de Grafana se carga solo al abrir http://localhost:3000.

## Pruebas

```bash
docker compose run --rm --build pruebas       # reglas y casos de uso, sin base de datos
docker compose run --rm --build acid          # propiedades ACID con PostgreSQL real
docker compose run --rm --build pruebas-api   # autenticación, permisos y errores
docker compose --profile acid down            # apaga la base de pruebas
```

Las pruebas usan una base aparte y no tocan los datos del sistema.

### Concurrencia en vivo

Con el sistema levantado y Python instalado:

```bash
python demo/concurrencia.py
```

Dos estudiantes piden el último proyector a la vez y solo uno lo consigue.
