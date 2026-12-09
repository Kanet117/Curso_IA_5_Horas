from types import SimpleNamespace

from fastapi.testclient import TestClient

import ia
import main


def test_recuerda_la_conversacion(monkeypatch):
    peticiones = []

    def crear(**kwargs):
        peticiones.append(kwargs)
        return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=f"r{len(peticiones)}"))])

    cliente = SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=crear)))
    monkeypatch.setattr(ia, "cliente_chat", lambda: (cliente, "m"))
    with TestClient(main.app) as http:
        http.post("/mensajes", json={"phone": "777", "message": "Me llamo Ana"})
        http.post("/mensajes", json={"phone": "777", "message": "¿Cómo me llamo?"})
        http.post("/mensajes", json={"phone": "888", "message": "Hola"})
    assert [m["content"] for m in peticiones[1]["messages"][1:]] == ["Me llamo Ana", "r1", "¿Cómo me llamo?"]
    assert len(peticiones[2]["messages"]) == 2  # otro número, otra memoria
