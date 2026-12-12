-- Datos de prueba para la demostración (no son cuentas reales).
-- Las claves se guardan cifradas con bcrypt, nunca en texto plano.

INSERT INTO usuarios (usuario, nombre, clave_hash, rol) VALUES
    ('ana',   'Ana Torres',        crypt('ana123',   gen_salt('bf')), 'estudiante'),
    ('juan',  'Juan Pérez',        crypt('juan123',  gen_salt('bf')), 'estudiante'),
    ('pedro', 'Pedro Vera',        crypt('pedro123', gen_salt('bf')), 'estudiante'),
    ('lab',   'Encargado del lab', crypt('lab123',   gen_salt('bf')), 'encargado');

-- Solo hay 1 proyector: sirve para probar dos pedidos al mismo tiempo
INSERT INTO equipos (codigo, nombre, total, disponibles) VALUES
    ('LAP', 'Laptop',       5,  5),
    ('PRO', 'Proyector',    1,  1),
    ('OSC', 'Osciloscopio', 2,  2),
    ('MUL', 'Multímetro',  10,  9),
    ('ARD', 'Kit Arduino',  8,  8);

-- Pedro tiene un préstamo atrasado (por eso hay 9 multímetros y no 10)
INSERT INTO prestamos (usuario_id, fecha_prestamo, fecha_limite)
SELECT id, now() - INTERVAL '10 days', now() - INTERVAL '3 days'
FROM usuarios WHERE usuario = 'pedro';

INSERT INTO detalle_prestamo (prestamo_id, equipo_id, cantidad)
SELECT p.id, e.id, 1
FROM prestamos p, equipos e
WHERE e.codigo = 'MUL';
