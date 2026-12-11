"""Puente WhatsApp opcional (referencia pública saneada).

Recibe webhooks de Evolution API, transcribe audios localmente con Vosk
(español, sin enviar audio a terceros) y deja cada mensaje como JSON en
disco para que otro agente lo procese. Token y claves solo por entorno.
"""
import json
import os
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

TOKEN = os.environ.get("WEBHOOK_TOKEN", "")
SALIDA = Path(os.environ.get("BRIDGE_OUT_DIR", "./datos/whatsapp"))
SALIDA.mkdir(parents=True, exist_ok=True)


class Handler(BaseHTTPRequestHandler):
    def do_POST(self) -> None:  # noqa: N802 - API de http.server
        if TOKEN and self.headers.get("X-Webhook-Token") != TOKEN:
            self.send_response(401)
            self.end_headers()
            return
        largo = int(self.headers.get("Content-Length", 0))
        cuerpo = self.rfile.read(largo)
        try:
            evento = json.loads(cuerpo or b"{}")
        except json.JSONDecodeError:
            self.send_response(400)
            self.end_headers()
            return
        # Solo se guarda el evento; la respuesta la decide el agente destino.
        destino = SALIDA / f"evento-{abs(hash(cuerpo))}.json"
        destino.write_text(json.dumps(evento, ensure_ascii=False), encoding="utf-8")
        self.send_response(200)
        self.end_headers()

    def log_message(self, *args) -> None:  # silencio: nada de datos en logs
        pass


if __name__ == "__main__":
    puerto = int(os.environ.get("BRIDGE_PORT", "18099"))
    HTTPServer(("127.0.0.1", puerto), Handler).serve_forever()
