"""Demostración en vivo: dos estudiantes piden el último proyector a la vez.

Uso (con el sistema levantado):  python demo/concurrencia.py
Solo usa la librería estándar de Python.
"""

import json
import sys
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from urllib import error, request

API = "http://localhost:8000"


def llamar(ruta, cuerpo=None, token=None):
    """Hace una petición y devuelve (código, respuesta). Con cuerpo es POST."""
    cabeceras = {"Content-Type": "application/json"}
    if token:
        cabeceras["Authorization"] = f"Bearer {token}"
    datos = None if cuerpo is None else json.dumps(cuerpo).encode()

    try:
        with request.urlopen(request.Request(API + ruta, datos, cabeceras), timeout=20) as r:
            return r.status, json.load(r)
    except error.HTTPError as e:
        return e.code, json.load(e)


def entrar(usuario):
    # Claves de prueba definidas en db/02-datos.sql
    codigo, respuesta = llamar("/sesion", {"usuario": usuario, "clave": f"{usuario}123"})
    if codigo != 200:
        sys.exit(f"No se pudo iniciar sesión con {usuario}: {respuesta}")
    return respuesta["token"]


def proyectores(token):
    equipos = llamar("/equipos", token=token)[1]
    return next(e["disponibles"] for e in equipos if e["codigo"] == "PRO")


def main():
    try:
        tokens = {nombre: entrar(nombre) for nombre in ("ana", "juan", "lab")}
    except error.URLError:
        sys.exit("No hay respuesta. ¿Está levantado el sistema? docker compose up -d")

    print(f"Proyectores disponibles: {proyectores(tokens['lab'])}")
    print("Ana y Juan lo piden en el mismo instante...\n")

    salida = Barrier(2)

    def pedir(nombre):
        salida.wait()
        pedido = {"equipos": [{"codigo": "PRO", "cantidad": 1}]}
        return nombre, llamar("/prestamos", pedido, tokens[nombre])

    with ThreadPoolExecutor(2) as hilos:
        resultados = list(hilos.map(pedir, ["ana", "juan"]))

    ganado = None
    for nombre, (codigo, respuesta) in resultados:
        if codigo == 201:
            ganado = respuesta["id"]
            print(f"  {nombre:5} -> 201  préstamo #{ganado} creado")
        else:
            print(f"  {nombre:5} -> {codigo}  {respuesta['mensaje']}")

    print(f"\nProyectores disponibles: {proyectores(tokens['lab'])}")

    # Se devuelve para poder repetir la demostración
    if ganado:
        llamar(f"/prestamos/{ganado}/devolucion", {}, tokens["lab"])
        print(f"Préstamo #{ganado} devuelto. Disponibles: {proyectores(tokens['lab'])}")


if __name__ == "__main__":
    main()
