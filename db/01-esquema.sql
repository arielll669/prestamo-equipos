-- Las restricciones (CHECK, UNIQUE, REFERENCES) son la última defensa
-- de la consistencia: la base rechaza datos inválidos aunque el código falle.

CREATE EXTENSION IF NOT EXISTS pgcrypto;

CREATE TABLE usuarios (
    id          INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    usuario     TEXT NOT NULL UNIQUE,
    nombre      TEXT NOT NULL,
    clave_hash  TEXT NOT NULL,
    rol         TEXT NOT NULL CHECK (rol IN ('estudiante', 'encargado'))
);

CREATE TABLE equipos (
    id           INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    codigo       TEXT NOT NULL UNIQUE,
    nombre       TEXT NOT NULL,
    total        INTEGER NOT NULL CHECK (total >= 0),
    disponibles  INTEGER NOT NULL,
    -- Nunca negativo ni mayor a lo que existe
    CHECK (disponibles >= 0 AND disponibles <= total)
);

CREATE TABLE prestamos (
    id                INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    usuario_id        INTEGER NOT NULL REFERENCES usuarios (id),
    fecha_prestamo    TIMESTAMPTZ NOT NULL DEFAULT now(),
    fecha_limite      TIMESTAMPTZ NOT NULL,
    fecha_devolucion  TIMESTAMPTZ,          -- vacío = todavía no devuelve
    CHECK (fecha_limite > fecha_prestamo),
    CHECK (fecha_devolucion >= fecha_prestamo)
);

-- Qué equipos lleva cada préstamo (un préstamo puede tener varios)
CREATE TABLE detalle_prestamo (
    prestamo_id  INTEGER NOT NULL REFERENCES prestamos (id) ON DELETE CASCADE,
    equipo_id    INTEGER NOT NULL REFERENCES equipos (id),
    cantidad     INTEGER NOT NULL CHECK (cantidad > 0),
    PRIMARY KEY (prestamo_id, equipo_id)
);

-- Acelera la búsqueda de préstamos pendientes de un estudiante
CREATE INDEX prestamos_pendientes ON prestamos (usuario_id)
    WHERE fecha_devolucion IS NULL;
