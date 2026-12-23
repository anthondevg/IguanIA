"""PostgreSQL de desarrollo en Windows o conexión a una instancia dedicada."""

import os
import secrets
import subprocess
from pathlib import Path
from threading import Lock

import psycopg

BASE = Path(__file__).resolve().parents[2] / "work" / "busqueda"
DATOS = BASE / "datos"
CLAVE = BASE / "clave"
PUERTO = 55439
bloqueo = Lock()


def ejecutar(programa, *args):
    import pgserver

    binario = Path(pgserver.__file__).parent / "pginstall" / "bin" / (programa + ".exe")
    return subprocess.run(
        [str(binario), "-D", str(DATOS), *args],
        check=True,
        stdout=subprocess.DEVNULL,
        creationflags=subprocess.CREATE_NO_WINDOW,
    )


def iniciar():
    with bloqueo:
        BASE.mkdir(parents=True, exist_ok=True)
        if not (DATOS / "PG_VERSION").exists():
            if not CLAVE.exists():
                CLAVE.write_text(secrets.token_urlsafe(32), encoding="ascii")
            ejecutar(
                "initdb",
                "--auth=scram-sha-256",
                "--encoding=UTF8",
                "--locale=C",
                "-U",
                "iguania",
                "--pwfile=" + str(CLAVE),
            )
        if not (DATOS / "postmaster.pid").exists():
            ejecutar(
                "pg_ctl",
                "-l",
                str(BASE / "postgres.log"),
                "-o",
                f"-h 127.0.0.1 -p {PUERTO}",
                "-w",
                "start",
            )


def conectar():
    dsn = os.getenv("IGUANIA_PG_DSN")
    if dsn:
        return psycopg.connect(dsn, connect_timeout=4)
    iniciar()
    return psycopg.connect(
        host="127.0.0.1",
        port=PUERTO,
        user="iguania",
        dbname="postgres",
        password=CLAVE.read_text(encoding="ascii").strip(),
        connect_timeout=3,
    )


if __name__ == "__main__":
    import sys

    if sys.argv[1:] == ["stop"] and (DATOS / "postmaster.pid").exists():
        ejecutar("pg_ctl", "-m", "fast", "-w", "stop")
