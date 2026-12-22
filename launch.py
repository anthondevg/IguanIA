import socket
import threading
import webbrowser

import uvicorn

if __name__ == "__main__":
    with socket.socket() as listener:
        try:
            listener.bind(("127.0.0.1", 8033))
        except OSError:
            listener.bind(("127.0.0.1", 0))
        port = listener.getsockname()[1]
        listener.listen()
        print(f"IguanIA http://127.0.0.1:{port}   Ctrl+C para detener", flush=True)
        from api import app

        threading.Timer(1, webbrowser.open, args=[f"http://127.0.0.1:{port}"]).start()
        uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port)).run(
            sockets=[listener]
        )
