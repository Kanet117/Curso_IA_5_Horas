"""Clase 1: tu primera API con IA. Recibe un mensaje y responde con el modelo.

Correr:  uvicorn main:app --reload      Probar:  python simulador.py
"""
from fastapi import FastAPI, HTTPException

import ia
from interfaces import Mensaje

app = FastAPI(title="Clase 1 · Primera API con IA")

PROMPT = "Eres un asistente servicial que responde preguntas de forma breve y clara, en español."


@app.post("/mensajes")
def chat(req: Mensaje):
    # 1. Más adelante: usuario + historial (clase 2)
    # 2. Más adelante: conocimiento propio con RAG (proyecto final)
    # 3. Prompt
    mensajes = [
        {"role": "system", "content": PROMPT},
        {"role": "user", "content": req.message},
    ]
    # 4. Respuesta de la IA
    try:
        cliente, modelo = ia.cliente_chat()
        respuesta = cliente.chat.completions.create(model=modelo, messages=mensajes, temperature=0.0)
    except Exception as error:
        raise HTTPException(502, f"La IA no respondió: {error}")
    return {"response": respuesta.choices[0].message.content}
