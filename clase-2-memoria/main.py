"""Clase 2: el bot recuerda. Guarda usuarios y mensajes en una base de datos.

Correr:  uvicorn main:app --reload      Probar:  python simulador.py
"""
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException
from sqlalchemy.orm import Session

import ia
from database import get_chat_history, get_db, get_or_create_user, init_db, save_message
from interfaces import Mensaje

PROMPT = "Eres un asistente servicial que responde preguntas de forma breve y clara, en español."


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    yield


app = FastAPI(title="Clase 2 · Bot con memoria", lifespan=lifespan)


@app.post("/mensajes")
def chat(req: Mensaje, db: Session = Depends(get_db)):
    # 1. Usuario + historial (base de datos)
    user, _nuevo = get_or_create_user(db, req.phone)
    historial = get_chat_history(db, user.id, limit=10)
    # 2. Prompt + historial + mensaje nuevo
    mensajes = [{"role": "system", "content": PROMPT}, *historial, {"role": "user", "content": req.message}]
    # 3. Respuesta de la IA
    try:
        cliente, modelo = ia.cliente_chat()
        respuesta = cliente.chat.completions.create(model=modelo, messages=mensajes, temperature=0.0)
    except Exception as error:
        raise HTTPException(502, f"La IA no respondió: {error}")
    texto = respuesta.choices[0].message.content or ""
    # 4. Guardar la conversación
    save_message(db, user.id, "user", req.message)
    save_message(db, user.id, "assistant", texto)
    return {"response": texto}
