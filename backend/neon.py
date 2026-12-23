"""Transporte opcional para redes sin acceso al puerto PostgreSQL de Neon."""

import socket
from contextlib import suppress
from threading import Thread
from urllib.parse import urlsplit

import psycopg
from websockets.exceptions import WebSocketException
from websockets.sync.client import connect


def enviar(canal, ws):
    try:
        while bloque := canal.recv(65536):
            ws.send(bloque)
    except (OSError, WebSocketException):
        pass
    finally:
        ws.close()


def recibir(listener, ws):
    # El puerto efímero solo admite una conexión local y se cierra al aceptar.
    try:
        with listener:
            canal, _ = listener.accept()
        with canal:
            Thread(target=enviar, args=(canal, ws), daemon=True).start()
            try:
                for mensaje in ws:
                    canal.sendall(mensaje)
            finally:
                with suppress(OSError):
                    canal.shutdown(socket.SHUT_RDWR)
    except (OSError, WebSocketException):
        pass
    finally:
        ws.close()


def conectar_websocket(dsn):
    host = urlsplit(dsn).hostname
    if not host or not host.endswith(".neon.tech"):
        raise ValueError("El transporte WebSocket requiere una URI de Neon.")
    ws = connect(f"wss://{host}/v2", open_timeout=10, close_timeout=2, compression=None)
    listener = socket.socket()
    try:
        listener.bind(("127.0.0.1", 0))
        listener.listen(1)
        listener.settimeout(10)
        puerto = listener.getsockname()[1]
        Thread(target=recibir, args=(listener, ws), daemon=True).start()
        # TLS y la verificación del certificado ya los realiza WSS.
        # libpq solo abre el tramo de loopback. El canal remoto usa TLS de extremo a servidor.
        return psycopg.connect(
            dsn,
            host="127.0.0.1",
            hostaddr="127.0.0.1",
            port=puerto,
            sslmode="disable",
            channel_binding="disable",
            connect_timeout=12,
            prepare_threshold=None,
        )
    except Exception:
        listener.close()
        ws.close()
        raise
