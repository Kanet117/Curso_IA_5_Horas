"""Clientes de IA en la nube con el SDK de OpenAI (formato estándar de la industria).

PROVEEDOR=gemini (por defecto) o deepseek. Los embeddings siempre son de Gemini,
porque DeepSeek no ofrece embeddings.
"""
import os

from dotenv import find_dotenv, load_dotenv
from openai import OpenAI

load_dotenv(find_dotenv(usecwd=True))

PROVEEDORES = {
    "gemini": {
        "base_url": "https://generativelanguage.googleapis.com/v1beta/openai/",
        "clave": "GEMINI_API_KEY",
        "modelo": "gemini-3.8-flash",
    },
    "deepseek": {
        "base_url": "https://api.deepseek.com",
        "clave": "DEEPSEEK_API_KEY",
        "modelo": "deepseek-flash",
    },
}
MODELO_EMBEDDINGS = os.getenv("MODELO_EMBEDDINGS", "gemini-embedding-2")


def _cliente(nombre: str) -> OpenAI:
    datos = PROVEEDORES[nombre]
    clave = os.getenv(datos["clave"], "").strip()
    if not clave:
        raise RuntimeError(f"Falta {datos['clave']} (variable de entorno o archivo .env).")
    return OpenAI(api_key=clave, base_url=datos["base_url"])


def proveedor() -> str:
    nombre = os.getenv("PROVEEDOR", "gemini").strip().lower()
    if nombre not in PROVEEDORES:
        raise RuntimeError(f"PROVEEDOR debe ser uno de: {', '.join(PROVEEDORES)}")
    return nombre


def cliente_chat() -> tuple[OpenAI, str]:
    nombre = proveedor()
    modelo = os.getenv("MODELO_CHAT") or PROVEEDORES[nombre]["modelo"]
    return _cliente(nombre), modelo


def cliente_embeddings() -> tuple[OpenAI, str]:
    return _cliente("gemini"), MODELO_EMBEDDINGS
