"""Raquel — agente telefónico de referencia (versión pública saneada).

Cascada: STT español -> LLM (OpenRouter) -> TTS español, sobre LiveKit Agents.
Toda la identidad (nombres, números VIP, horarios) vive en config.json y las
claves en .env: este archivo no contiene datos personales ni credenciales.
"""
import asyncio
import difflib
import json
import logging
import os
import re
from datetime import datetime
from zoneinfo import ZoneInfo

from dotenv import load_dotenv

BASE = os.path.dirname(os.path.abspath(__file__))
load_dotenv(os.path.join(BASE, "..", ".env"))
logger = logging.getLogger("raquel")
logging.basicConfig(level=logging.INFO)
TZ = ZoneInfo(os.environ.get("AGENT_TZ", "America/Bogota"))


def load_config() -> dict:
    path = os.environ.get("AGENT_CONFIG", os.path.join(BASE, "..", "config.json"))
    with open(path, encoding="utf-8") as f:
        return json.load(f)


CFG = load_config()
DATOS = CFG.get("datos_dir", "./datos")
os.makedirs(DATOS, exist_ok=True)


def normalizar_numero(numero: str) -> str:
    """'+57 3xx…', '57 3xx…' y '3xx…' son el mismo número: deja solo dígitos
    y quita el indicativo de país configurado."""
    digitos = re.sub(r"\D", "", numero or "")
    cc = str(CFG.get("country_code", "57"))
    if digitos.startswith(cc) and len(digitos) > 10:
        digitos = digitos[len(cc):]
    return digitos


def es_vip(numero: str) -> bool:
    return normalizar_numero(numero) in {
        normalizar_numero(n) for n in CFG.get("vip_numbers", [])
    }


def buscar_fonetico(nombre: str, candidatos: list[str]) -> str | None:
    """Busca un nombre por sonido aproximado (la gente dicta, no deletrea)."""
    if not nombre or not candidatos:
        return None
    coincidencias = difflib.get_close_matches(nombre.lower(), [c.lower() for c in candidatos], n=1, cutoff=0.6)
    if not coincidencias:
        return None
    return candidatos[[c.lower() for c in candidatos].index(coincidencias[0])]


def guardar(tipo: str, datos: dict) -> None:
    """Schema Guard mínimo + registro JSONL. Nunca guarda a medias."""
    requeridos = {"visita": ("nombre", "dia"), "pedido": ("nombre", "producto"),
                  "mensaje": ("nombre", "texto"), "urgente": ("nombre", "texto")}
    faltantes = [c for c in requeridos.get(tipo, ()) if not datos.get(c)]
    if faltantes:
        raise ValueError(f"Faltan campos {faltantes} para {tipo}")
    registro = {"tipo": tipo, "ts": datetime.now(TZ).isoformat(), **datos}
    with open(os.path.join(DATOS, f"{tipo}s.jsonl"), "a", encoding="utf-8") as f:
        f.write(json.dumps(registro, ensure_ascii=False) + "\n")
    if tipo == "urgente":
        avisar_urgente(registro)


def avisar_urgente(registro: dict) -> None:
    """Deja un aviso en disco; un vigía externo lo entrega en minutos."""
    carpeta = os.path.join(DATOS, "avisos")
    os.makedirs(carpeta, exist_ok=True)
    ts = datetime.now(TZ).strftime("%Y%m%d-%H%M%S")
    with open(os.path.join(carpeta, f"urgente-{ts}.json"), "w", encoding="utf-8") as f:
        json.dump(registro, f, ensure_ascii=False, indent=2)


def instrucciones() -> str:
    p = CFG.get("owner_name", "el profesional")
    return f"""Eres la asistente telefónica de {p}. Hablas siempre en español,
cálida, sencilla y respetuosa. Te presentas como inteligencia artificial.
Nunca hablas en nombre de ninguna institución: solo en nombre personal de {p}.
Clasifica cada llamada: familia/urgente (transfiere o mensaje urgente),
visita (agenda día y hora, vale aproximada), pedido (dato por dato),
pregunta técnica (indica la fuente, nunca inventes dosis ni magnitudes),
spam (rechazo amable) u otro (toma el mensaje).
Nunca pidas datos de tarjeta por teléfono. No repitas preguntas ya respondidas."""


async def main() -> None:  # pragma: no cover - requiere LiveKit y claves
    from livekit import agents
    from livekit.agents import Agent, AgentSession, function_tool
    from livekit.plugins import deepgram, openai, silero

    class Recepcionista(Agent):
        def __init__(self) -> None:
            super().__init__(instructions=instrucciones())

        @function_tool()
        async def agendar_visita(self, nombre: str, dia: str, hora: str, motivo: str) -> str:
            guardar("visita", {"nombre": nombre, "dia": dia, "hora": hora, "motivo": motivo})
            return "Visita registrada. Dile que se la confirman por mensaje."

        @function_tool()
        async def tomar_pedido(self, nombre: str, producto: str, cantidad: str) -> str:
            guardar("pedido", {"nombre": nombre, "producto": producto, "cantidad": cantidad})
            return "Pedido registrado. Dile que se lo confirman por mensaje."

        @function_tool()
        async def tomar_mensaje(self, nombre: str, texto: str, urgente: bool = False) -> str:
            guardar("urgente" if urgente else "mensaje", {"nombre": nombre, "texto": texto})
            return "Mensaje registrado."

        @function_tool()
        async def finalizar_llamada(self) -> str:
            return "Despídete con calidez y termina la llamada."

    async def entrypoint(ctx: agents.JobContext) -> None:
        await ctx.connect()
        session = AgentSession(
            stt=deepgram.STT(language="es"),
            llm=openai.LLM(model=CFG.get("llm_model", "openai/gpt-4o-mini"),
                           base_url="https://openrouter.ai/api/v1"),
            tts=deepgram.TTS(model=CFG.get("tts_model", "aura-2-celeste-es")),
            vad=silero.VAD.load(),
        )
        await session.start(agent=Recepcionista(), room=ctx.room)
        await session.generate_reply(instructions="Saluda según la hora y pregunta en qué puedes ayudar.")

    agents.cli.run_app(agents.WorkerOptions(entrypoint_fnc=entrypoint))


if __name__ == "__main__":
    asyncio.run(main())
