# SolarBot · asistente de ventas con IA

Proyecto final del curso. Simula el bot de WhatsApp de una empresa ficticia de paneles solares:

- **Memoria** por número de teléfono (SQLite, o Postgres con `DATABASE_URL`).
- **RAG**: lee `data/conocimiento.pdf`, lo guarda por página en Qdrant (en memoria) y cita la fuente: *(Fuente: Pag 2)*.
- **Etapas de venta**: onboarding → qualifying → closed.
- **Herramientas**: guarda nombre, correo y etapa del cliente; manda un correo solo al correo que el propio cliente dio.
- Prompt con las técnicas del curso (rol, contexto, cadena de pensamiento, ejemplos y prohibiciones) en `prompts/sistema.txt`.

```bash
pip install -r requirements.txt
cp .env.example .env            # GEMINI_API_KEY
uvicorn main:app --reload
python simulador.py             # en otra terminal
```

| Archivo | Qué hace |
|---|---|
| `main.py` | Ruta `/webhook`: junta historial + RAG + prompt y ejecuta herramientas. |
| `rag.py` | Indexa el PDF y busca los 3 fragmentos más parecidos. |
| `tools.py` | Definición y lógica de las herramientas. |
| `database.py` | Usuarios y mensajes. |
| `ia.py` | Cliente de Gemini o DeepSeek con el SDK de OpenAI. |
| `prompts/generar_pdf.txt` | El prompt con el que se generó el PDF de la empresa ficticia. |
