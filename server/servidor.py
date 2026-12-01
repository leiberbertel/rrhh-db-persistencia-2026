import json
import os
import socketserver
import sys
from datetime import date, datetime
from decimal import Decimal

from operaciones import ErrorPeticion, ejecutar


def a_texto(valor):
    if isinstance(valor, Decimal):
        return str(valor)
    if isinstance(valor, (date, datetime)):
        return valor.isoformat()
    raise TypeError(f"No se puede convertir {type(valor).__name__}")


def procesar(texto):
    try:
        peticion = json.loads(texto)
    except json.JSONDecodeError:
        return "?", {"ok": False, "error": "La petición no es un JSON válido"}
    op = str(peticion.get("op", "?")).upper() if isinstance(peticion, dict) else "?"
    try:
        return op, ejecutar(peticion)
    except ErrorPeticion as error:
        return op, {"ok": False, "error": str(error)}
    except Exception as error:
        return op, {"ok": False, "error": f"Error interno del servidor: {error}"}


class Manejador(socketserver.StreamRequestHandler):
    def handle(self):
        cliente = f"{self.client_address[0]}:{self.client_address[1]}"
        print(f"Cliente conectado {cliente}", flush=True)
        try:
            for linea in self.rfile:
                texto = linea.decode("utf-8", errors="replace").strip()
                if not texto:
                    continue
                op, respuesta = procesar(texto)
                estado = "ok" if respuesta["ok"] else "error"
                print(f"{cliente} {op} -> {estado}", flush=True)
                salida = json.dumps(respuesta, ensure_ascii=False, default=a_texto) + "\n"
                self.wfile.write(salida.encode("utf-8"))
        except ConnectionError:
            pass
        print(f"Cliente desconectado {cliente}", flush=True)


class Servidor(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True


def main():
    host = sys.argv[1] if len(sys.argv) > 1 else os.getenv("SERVER_HOST", "0.0.0.0")
    puerto = int(sys.argv[2]) if len(sys.argv) > 2 else int(os.getenv("SERVER_PORT", "5000"))
    with Servidor((host, puerto), Manejador) as servidor:
        print(f"Servidor RRHH escuchando en {host}:{puerto}", flush=True)
        try:
            servidor.serve_forever()
        except KeyboardInterrupt:
            print("Servidor detenido", flush=True)


if __name__ == "__main__":
    main()
