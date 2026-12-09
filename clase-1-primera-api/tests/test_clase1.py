from types import SimpleNamespace

from fastapi.testclient import TestClient

import ia
import main


def cliente_falso(peticiones):
    def crear(**kwargs):
        peticiones.append(kwargs)
        return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content="¡Hola!"))])

    return SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=crear)))


def test_responde(monkeypatch):
    peticiones = []
    monkeypatch.setattr(ia, "cliente_chat", lambda: (cliente_falso(peticiones), "m"))
    r = TestClient(main.app).post("/mensajes", json={"phone": "555", "message": "hola"})
    assert r.json() == {"response": "¡Hola!"}
    assert peticiones[0]["messages"][-1] == {"role": "user", "content": "hola"}


def test_sin_clave_da_error_claro(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.setenv("PROVEEDOR", "gemini")
    r = TestClient(main.app).post("/mensajes", json={"phone": "555", "message": "hola"})
    assert r.status_code == 502 and "GEMINI_API_KEY" in r.json()["detail"]
