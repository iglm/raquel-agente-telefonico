# Arquitectura y decisiones

## Piezas

| Pieza | Elección | Por qué |
|---|---|---|
| Voz en vivo | LiveKit Agents (Python) + LiveKit SIP + Redis | Código abierto, sala por llamante, herramientas tipadas |
| Número y SIP | Twilio (piloto) / Telnyx (alternativa) | Troncal SIP conectable a un agente externo propio |
| Oído (STT) | Deepgram Nova, español | Latencia baja, buen español rural |
| Cerebro (LLM) | Modelo barato vía OpenRouter | Centavos por llamada; la cuota premium no se toca |
| Voz (TTS) | Deepgram Aura-2, español | Voz cálida, ganancia alta con limitador |
| Datos | JSONL en disco + informe diario | Simple, auditable, sin base de datos que mantener |
| WhatsApp (opcional) | Evolution API + Vosk local | Audios transcritos sin salir del servidor |

## Alternativas descartadas

- **Plataformas cerradas de call-center con IA propia:** el número no se puede
  conectar a un agente externo; quedas preso del agente y del precio del proveedor.
- **Bots de Telegram para voz:** no pueden recibir llamadas de voz.
- **WhatsApp Business Calling API:** viable como fase 2, pero más nuevo, caro y
  enredado de montar que un número SIP.
- **Modelos de voz con licencia no comercial:** puerta de licencia antes de
  adoptar cualquier herramienta, pesos incluidos.

## Flujo de despliegue

```mermaid
flowchart LR
    A[Comprar número virtual] --> B[Troncal SIP entrante/saliente]
    B --> C[LiveKit SIP + Redis]
    C --> D[Regla de despacho:<br/>una sala por llamante]
    D --> E[Agente systemd<br/>Restart=always]
    E --> F[Llamada de prueba<br/>haciendo de cliente]
    F --> G{Batería de pruebas}
    G -->|Falla| H[Ajuste de guion]
    H --> F
    G -->|Pasa| I[En vivo + informe diario]
```
