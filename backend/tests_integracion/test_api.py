# La API completa: autenticación, permisos, errores y el ciclo de un préstamo.
import pytest
from fastapi.testclient import TestClient

from app.main import app

# Claves de prueba definidas en db/02-datos.sql
CLAVES = {"ana": "ana123", "pedro": "pedro123", "lab": "lab123"}


@pytest.fixture(scope="module")
def cliente():
    with TestClient(app, raise_server_exceptions=False) as c:
        yield c


@pytest.fixture(autouse=True)
def datos_limpios(cliente):
    with app.state.base_datos.conexion() as conn:
        conn.execute("TRUNCATE prestamos CASCADE")
        conn.execute("DELETE FROM equipos WHERE codigo = 'TAB'")
        conn.execute("UPDATE equipos SET disponibles = total")


def entrar(cliente, usuario: str) -> dict:
    """Inicia sesión y devuelve la cabecera con el token."""
    r = cliente.post("/sesion", json={"usuario": usuario, "clave": CLAVES[usuario]})
    assert r.status_code == 200
    return {"Authorization": f"Bearer {r.json()['token']}"}


def pedir(cliente, cabecera, codigo="LAP", cantidad=1):
    cuerpo = {"equipos": [{"codigo": codigo, "cantidad": cantidad}]}
    return cliente.post("/prestamos", json=cuerpo, headers=cabecera)


@pytest.mark.parametrize("usuario, clave", [("ana", "mala"), ("nadie", "mala")])
def test_credenciales_incorrectas(cliente, usuario, clave):
    r = cliente.post("/sesion", json={"usuario": usuario, "clave": clave})

    assert r.status_code == 401
    assert r.json()["mensaje"] == "Usuario o clave incorrectos"


@pytest.mark.parametrize("cabecera", [{}, {"Authorization": "Bearer inventado"}])
def test_sin_token_valido_no_hay_acceso(cliente, cabecera):
    assert cliente.get("/equipos", headers=cabecera).status_code == 401


def test_cada_rol_hace_solo_lo_suyo(cliente):
    assert pedir(cliente, entrar(cliente, "lab")).status_code == 403
    r = cliente.post("/prestamos/1/devolucion", headers=entrar(cliente, "ana"))
    assert r.status_code == 403


def test_ciclo_completo_de_un_prestamo(cliente):
    ana, lab = entrar(cliente, "ana"), entrar(cliente, "lab")

    creado = pedir(cliente, ana, "lap", 2)
    assert creado.status_code == 201
    assert creado.json()["estado"] == "pendiente"
    assert len(cliente.get("/prestamos", headers=ana).json()) == 1

    ruta = f"/prestamos/{creado.json()['id']}/devolucion"
    assert cliente.post(ruta, headers=lab).json()["estado"] == "devuelto"
    assert cliente.post(ruta, headers=lab).status_code == 409


def test_cada_error_tiene_su_codigo(cliente):
    ana = entrar(cliente, "ana")

    assert pedir(cliente, ana, "PRO", 2).json()["error"] == "SinDisponibilidad"
    assert pedir(cliente, ana, "LAP", 4).json()["error"] == "LimiteSuperado"
    assert pedir(cliente, ana, "LAP", 0).status_code == 400
    assert cliente.post("/prestamos", json={"equipos": []}, headers=ana).status_code == 400
    assert pedir(cliente, ana, "XXX").status_code == 404
    assert pedir(cliente, ana, "LAP", "muchas").status_code == 422
    assert cliente.post("/prestamos/999999999999/devolucion", headers=entrar(cliente, "lab")).status_code == 404


def test_con_atraso_no_se_presta(cliente):
    pedro = entrar(cliente, "pedro")
    assert pedir(cliente, pedro).status_code == 201
    with app.state.base_datos.conexion() as conn:
        conn.execute(
            "UPDATE prestamos SET fecha_prestamo = now() - INTERVAL '10 days',"
            " fecha_limite = now() - INTERVAL '3 days'"
        )

    r = pedir(cliente, pedro)

    assert r.status_code == 409
    assert r.json()["error"] == "PrestamoAtrasado"


def test_el_encargado_registra_un_equipo_una_sola_vez(cliente):
    lab = entrar(cliente, "lab")
    tablet = {"codigo": "tab", "nombre": "Tablet", "total": 4}

    assert cliente.post("/equipos", json=tablet, headers=lab).status_code == 201
    assert cliente.post("/equipos", json=tablet, headers=lab).status_code == 409
