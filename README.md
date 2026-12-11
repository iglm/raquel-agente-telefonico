<p align="center"><img src="assets/readme-hero.svg" alt="Raquel — Agente telefónico — Lucas Mateo Tabares Franco" width="100%"></p>

<div align="center">

# Raquel — Agente telefónico con IA

**Recepcionista de voz en español para un profesional de campo: contesta siempre, clasifica la llamada, agenda, toma pedidos y avisa lo urgente.**

![Licencia MIT](https://img.shields.io/badge/licencia-MIT-green)
![Python](https://img.shields.io/badge/Python-3.11%2B-blue)
![LiveKit](https://img.shields.io/badge/LiveKit-Agents-orange)
![Estado](https://img.shields.io/badge/estado-archivado%20como%20referencia-lightgrey)

Autor: **Lucas Mateo Tabares Franco** · [lucasmateo.cloud](https://lucasmateo.cloud)

</div>

> **Estado honesto:** este proyecto se construyó y probó en producción privada en noviembre de 2026, pero **nunca llegó a servir como canal principal** (el número virtual internacional encarecía la llamada para quien llamaba y la gente prefiere WhatsApp). El servicio quedó **apagado con respaldo** el 2026-12-11 y el código se publica saneado como referencia reutilizable. No contiene credenciales, números privados ni datos de clientes.

## 🔀 Flujos de trabajo

### 1. Arquitectura

```mermaid
flowchart LR
    A[Llamante] -->|PSTN| B[Twilio / Telnyx<br/>número virtual + SIP]
    B --> C[LiveKit SIP]
    C --> D[Agente Python<br/>LiveKit Agents]
    D --> E[STT español<br/>Deepgram Nova]
    D --> F[LLM barato<br/>vía OpenRouter]
    D --> G[TTS español<br/>Deepgram Aura]
    D --> H[(Archivos JSONL<br/>visitas · pedidos · urgentes)]
    H --> I[Informe diario<br/>+ aviso urgente]
    I --> J[Profesional]
```

### 2. Flujo de uso — triage de la llamada

```mermaid
flowchart TD
    A[Entra llamada] --> B{¿Número conocido<br/>o VIP?}
    B -->|Sí| C[Saludo por nombre]
    B -->|No| D[Pregunta de ubicación / motivo]
    C --> E{Clasificación}
    D --> E
    E -->|Familia / urgente| F[Transferir o mensaje URGENTE]
    E -->|Visita| G[Agendar día y hora aproximada]
    E -->|Pedido| H[Tomar pedido dato por dato]
    E -->|Pregunta técnica| I[Indicar fuente, no inventar dosis]
    E -->|Spam| J[Rechazo amable, solo conteo]
    E -->|Otro| K[Tomar mensaje]
    F --> L[Confirmación + cierre]
    G --> L
    H --> L
    I --> L
    K --> L
```

### 3. Verificación y calidad

```mermaid
flowchart LR
    A[Batería de llamadas<br/>de prueba] --> B[Transcripción<br/>por llamada]
    B --> C{¿Entendió bien?<br/>¿Dato completo?}
    C -->|No| D[Ajuste de guion / herramienta]
    D --> A
    C -->|Sí| E[Informe al profesional]
    E --> F[Productor ≠ verificador:<br/>otra persona revisa]
```

## Qué hace

| Capacidad | Detalle |
|---|---|
| Recepción 24/7 | Vive en un servidor, no en el teléfono del profesional: contesta aunque él esté en campo sin señal. |
| Triage inteligente | Familia/urgente → transferencia o aviso inmediato; visita → agenda; pedido → registro; spam → rechazo amable. |
| Identidad por número | Normaliza el caller ID (`+57…`, `57…`, local = mismo número) y saluda por nombre si está en la base local. |
| Búsqueda fonética | Encuentra nombres/fincas por sonido, no solo por ortografía exacta. |
| Schema Guard | Las herramientas de datos validan campos antes de guardar; nada de registros a medias. |
| Despedida atómica | Herramienta explícita de fin de llamada; no cuelga a mitad de frase. |
| Informe | Resumen diario + avisos urgentes en minutos, por el canal que el profesional ya usa. |
| Puente WhatsApp | Receptor webhook opcional (Evolution API) con transcripción local de audios (Vosk, español). |

## Reglas de diseño aprendidas

1. **Identidad personal, nunca institucional.** El agente habla en nombre del profesional, no de su empleador.
2. **Se presenta como IA.** Sin engaño: «Soy una inteligencia artificial».
3. **No cobra por voz.** Nunca pide datos de tarjeta por teléfono; el pago va por enlace.
4. **No inventa magnitudes.** Ante una pregunta técnica indica la fuente; dosis y umbrales los confirma el profesional.
5. **Hora aproximada vale.** «En la mañana» agenda; exigir hora exacta espanta a la gente de campo.
6. **Volumen alto con limitador.** Oyentes mayores, entornos ruidosos: ganancia + limitador suave.
7. **El canal manda.** Si la gente vive en WhatsApp, un número telefónico —y peor, internacional— no compite. Valida el canal antes de construir.

## Costos orientativos (2026-11, verificados entonces)

| Concepto | Costo aprox. |
|---|---|
| Número virtual (EE. UU.) | US$1,15/mes |
| Minuto entrante (SIP + STT + LLM + TTS) | ~US$0,03 |
| Minuto saliente a móvil Colombia | ~US$0,05 |
| 30 min/día | ~US$27/mes |

## Uso

```bash
cp examples/config.example.json config.json   # edita nombres, horarios, VIP
cp examples/.env.example .env                 # claves SOLO en .env, nunca en git
pip install -r requirements.txt
python src/agent.py start
```

Requiere: servidor con Docker, LiveKit + LiveKit SIP + Redis, un troncal SIP (Twilio/Telnyx), claves de Deepgram y de un LLM vía OpenRouter. Unidades systemd de ejemplo en `systemd/`.

## Estructura

```
src/agent.py               Agente de voz (triage, herramientas, informe)
src/whatsapp_receiver.py   Puente WhatsApp opcional (webhook + Vosk)
docs/ARQUITECTURA.md       Decisiones, alternativas descartadas y por qué
docs/LECCIONES.md          Qué falló, qué se aprendió, qué haría distinto
examples/                  Configuración y entorno de ejemplo (sin secretos)
systemd/                   Unidades de servicio de ejemplo
```

## Licencia

MIT — ver [LICENSE](LICENSE). Úsalo, adáptalo y publícalo con crédito.
