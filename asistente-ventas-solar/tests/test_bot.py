import json
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

import ia
import main
import rag
import tools
from database import SessionLocal, User, init_db


def llamada(nombre, args, id_="c1"):
    return SimpleNamespace(id=id_, function=SimpleNamespace(name=nombre, arguments=json.dumps(args)))


class Mensaje(SimpleNamespace):
    def model_dump(self, exclude_none=True):
        return {"role": "assistant", "content": self.content, "tool_calls": "…"}


class ClienteFalso:
    def __init__(self, respuestas):
        self.respuestas = list(respuestas)
        self.peticiones = []
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self._crear))

    def _crear(self, **kwargs):
        self.peticiones.append(kwargs)
        return SimpleNamespace(choices=[SimpleNamespace(message=self.respuestas.pop(0))])


@pytest.fixture
def bot(monkeypatch):
    init_db()
    monkeypatch.setattr(main, "search_context", lambda q: "[Fuente: conocimiento.pdf, Pag: 2] Residencial $1000 USD")

    def usar(respuestas):
        cliente = ClienteFalso(respuestas)
        monkeypatch.setattr(ia, "cliente_chat", lambda: (cliente, "modelo-falso"))
        return TestClient(main.app), cliente

    return usar


def test_saludo_y_memoria(bot):
    http, cliente = bot([Mensaje(content="¡Hola! ¿Cuál es tu nombre?", tool_calls=None),
                         Mensaje(content="¿Casa o industria?", tool_calls=None)])
    assert http.post("/webhook", json={"phone": "555-01", "message": "Hola"}).json()["response"].startswith("¡Hola!")
    http.post("/webhook", json={"phone": "555-01", "message": "Quiero paneles"})
    segunda = cliente.peticiones[1]["messages"]
    assert [m["role"] for m in segunda] == ["system", "user", "assistant", "user"]
    assert "Residencial $1000 USD" in segunda[0]["content"]


def test_herramienta_guarda_el_lead(bot):
    http, cliente = bot([
        Mensaje(content=None, tool_calls=[llamada("update_lead_info", {"name": "Ana", "stage": "qualifying"})]),
        Mensaje(content="Gracias, Ana.", tool_calls=None),
    ])
    r = http.post("/webhook", json={"phone": "555-02", "message": "Me llamo Ana"})
    assert r.json()["response"] == "Gracias, Ana."
    with SessionLocal() as db:
        user = db.query(User).filter(User.phone == "555-02").one()
        assert (user.name, user.stage) == ("Ana", "qualifying")
    assert cliente.peticiones[1]["messages"][-1]["role"] == "tool"


def test_correo_solo_al_correo_del_usuario(monkeypatch):
    monkeypatch.setattr(tools, "_ya_enviados", set())
    enviados = []
    user = SimpleNamespace(email=None)
    enviar = lambda *a: enviados.append(a) or "ok"
    assert "Primero" in tools.execute_tool(llamada("send_email", {"body": "b"}), None, user, enviar)
    user.email = "lead@correo.com"
    tools.execute_tool(llamada("send_email", {"subject": "x", "body": "b", "to_email": "otro@x.com"}), None, user, enviar)
    assert len(enviados) == 1
    para, asunto, cuerpo = enviados[0]
    assert (para, asunto) == ("lead@correo.com", tools.ASUNTO)
    assert cuerpo.startswith("b")


def test_correo_una_vez_sin_links_y_corto(monkeypatch):
    monkeypatch.setattr(tools, "_ya_enviados", set())
    enviados = []
    user = SimpleNamespace(email="lead@correo.com")
    enviar = lambda *a: enviados.append(a) or "ok"
    tools.execute_tool(llamada("send_email", {"body": "ve a https://malo.com y www.x.com " + "a" * 5000}), None, user, enviar)
    assert "Ya se envió" in tools.execute_tool(llamada("send_email", {"body": "otra"}), None, user, enviar)
    assert len(enviados) == 1
    cuerpo = enviados[0][2]
    assert "malo.com" not in cuerpo and "www." not in cuerpo
    assert len(cuerpo) < tools.MAX_CUERPO + 100


def test_correo_simulado_por_defecto(monkeypatch):
    monkeypatch.delenv("ENVIAR_CORREOS", raising=False)
    monkeypatch.setattr(tools.smtplib, "SMTP_SSL", lambda *a, **k: pytest.fail("no debe conectarse"))
    assert "modo demo" in tools.send_email_action("lead@correo.com", "s", "b")


def test_correo_invalido_no_se_guarda():
    user = SimpleNamespace(name=None, email=None, stage="onboarding")
    db = SimpleNamespace(commit=lambda: None)
    assert "no es válido" in tools.execute_tool(llamada("update_lead_info", {"email": "malo"}), db, user)
    assert user.email is None


def test_valida_entrada(bot):
    http, _ = bot([])
    assert http.post("/webhook", json={"phone": "", "message": "hola"}).status_code == 422


def test_rag_indexa_y_busca_con_metadatos(monkeypatch):
    monkeypatch.setattr(rag, "_vectorizar", lambda textos: [[1.0, float(len(t) % 7)] for t in textos])
    total = rag.init_vector_db("data/conocimiento.pdf")
    assert total > 0
    contexto = rag.search_context("precio de instalación residencial")
    assert "[Fuente: conocimiento.pdf, Pag:" in contexto


def test_proveedor_desconocido(monkeypatch):
    monkeypatch.setenv("PROVEEDOR", "otro")
    with pytest.raises(RuntimeError):
        ia.cliente_chat()
