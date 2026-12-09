# Curso: IA aplicada en 5 horas

Curso práctico para construir, paso a paso, un **asistente de ventas tipo WhatsApp** con IA: API, memoria, RAG y herramientas. Funciona con **Gemini** o **DeepSeek** en la nube (nada se descarga a la computadora).

| Carpeta | Qué aprendes |
|---|---|
| [presentaciones](presentaciones) | Las 4 presentaciones del curso: cómo funciona la IA, técnicas de prompt, bases de datos y RAG. |
| [clase-1-primera-api](clase-1-primera-api) | Tu primera API con FastAPI que responde con un modelo de IA. |
| [clase-2-memoria](clase-2-memoria) | El bot recuerda cada conversación por número de teléfono (SQLite). |
| [asistente-ventas-solar](asistente-ventas-solar) | Proyecto final: **SolarBot**, con RAG sobre un PDF (citando la página), etapas de venta y herramientas (guardar datos del cliente y mandar correo). |

## Cómo correr cualquier carpeta

```bash
cd clase-1-primera-api          # o la carpeta que quieras
python -m venv .venv
# Windows: .venv\Scripts\activate   ·   Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env            # pon tu GEMINI_API_KEY (o DEEPSEEK_API_KEY con PROVEEDOR=deepseek)
uvicorn main:app --reload       # terminal 1: el "cerebro"
python simulador.py             # terminal 2: simula WhatsApp
```

Claves: [Google AI Studio](https://aistudio.google.com/apikey) (Gemini) o [DeepSeek Platform](https://platform.deepseek.com/). El código usa el SDK de OpenAI apuntando a esos proveedores, que es el formato estándar de la industria.

## Pruebas

En cada carpeta: `pip install -r requirements-dev.txt && python -m pytest -q`. También corren solas en GitHub Actions.
