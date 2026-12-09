"""SolarBot: asistente de ventas tipo WhatsApp con memoria, RAG y herramientas.

Correr:  uvicorn main:app --reload      Probar:  python simulador.py
"""
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

import ia
from database import get_chat_history, get_db, get_or_create_user, init_db, save_message
from rag import init_vector_db, search_context
from tools import execute_tool, tools_schema

CARPETA = Path(__file__).parent
PLANTILLA = (CARPETA / "prompts" / "sistema.txt").read_text(encoding="utf-8")
MAX_RONDAS_HERRAMIENTAS = 3


@asynccontextmanager
async def lifespan(_app: FastAPI):
    print("🚀 Iniciando cerebro...")
    init_db()
    try:
        init_vector_db(str(CARPETA / "data" / "conocimiento.pdf"))
    except Exception as error:  # sin embeddings el bot sigue, pero sin RAG
        print(f"⚠️ RAG desactivado: {error}")
    yield


app = FastAPI(title="SolarBot", lifespan=lifespan)


class WebhookReq(BaseModel):
    phone: str = Field(min_length=1, max_length=40)
    message: str = Field(min_length=1, max_length=2000)


def armar_prompt(user, rag_context: str) -> str:
    return PLANTILLA.format(
        rag_context=rag_context or "(sin contexto para esta pregunta)",
        nombre=user.name or "No identificado",
        correo=user.email or "No proporcionado",
        etapa=user.stage,
    )


def conversar(cliente, modelo: str, mensajes: list, db: Session, user) -> str:
    """Llama al modelo; si pide herramientas, las ejecuta y vuelve a preguntar."""
    for _ in range(MAX_RONDAS_HERRAMIENTAS + 1):
        respuesta = cliente.chat.completions.create(
            model=modelo, messages=mensajes, tools=tools_schema, tool_choice="auto", temperature=0.0
        )
        mensaje = respuesta.choices[0].message
        if not mensaje.tool_calls:
            return mensaje.content or ""
        mensajes.append(mensaje.model_dump(exclude_none=True))
        for llamada in mensaje.tool_calls:
            mensajes.append({
                "role": "tool",
                "tool_call_id": llamada.id,
                "content": execute_tool(llamada, db, user),
            })
    return "Perdón, me trabé. ¿Me lo repites?"


@app.post("/webhook")
def chat(req: WebhookReq, db: Session = Depends(get_db)):
    user, _nuevo = get_or_create_user(db, req.phone)
    historial = get_chat_history(db, user.id, limit=10)
    try:
        rag_context = search_context(req.message) if len(req.message) > 5 else ""
    except Exception:
        rag_context = ""
    mensajes = [
        {"role": "system", "content": armar_prompt(user, rag_context)},
        *historial,
        {"role": "user", "content": req.message},
    ]
    try:
        cliente, modelo = ia.cliente_chat()
        texto = conversar(cliente, modelo, mensajes, db, user)
    except Exception as error:
        raise HTTPException(502, f"La IA no respondió: {error}")
    if texto:
        save_message(db, user.id, "user", req.message)
        save_message(db, user.id, "assistant", texto)
    return {"response": texto}
