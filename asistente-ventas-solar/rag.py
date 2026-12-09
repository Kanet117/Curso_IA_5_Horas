"""RAG: indexa el PDF por página en Qdrant (en memoria) y busca contexto con metadatos."""
import os

from pypdf import PdfReader
from qdrant_client import QdrantClient, models

import ia

COLECCION = "solar_knowledge"
qdrant = QdrantClient(location=":memory:")


def _vectorizar(textos: list[str]) -> list[list[float]]:
    cliente, modelo = ia.cliente_embeddings()
    vectores = []
    for inicio in range(0, len(textos), 100):  # la API acepta lotes de hasta 100
        respuesta = cliente.embeddings.create(input=textos[inicio:inicio + 100], model=modelo)
        vectores.extend(d.embedding for d in respuesta.data)
    return vectores


def trozos_del_pdf(ruta: str) -> list[dict]:
    """Corta cada página en líneas con sentido y guarda fuente y página."""
    nombre = os.path.basename(ruta)
    trozos = []
    for numero, pagina in enumerate(PdfReader(ruta).pages, start=1):
        for linea in (pagina.extract_text() or "").split("\n"):
            if len(linea.strip()) > 30:
                trozos.append({"text": linea.strip(), "source": nombre, "page": numero})
    return trozos


def init_vector_db(pdf_path: str = "data/conocimiento.pdf") -> int:
    if not os.path.exists(pdf_path):
        print(f"⚠️ No encontré {pdf_path}: el bot responderá sin RAG.")
        return 0
    trozos = trozos_del_pdf(pdf_path)
    if not trozos:
        return 0
    vectores = _vectorizar([t["text"] for t in trozos])
    if qdrant.collection_exists(COLECCION):
        qdrant.delete_collection(COLECCION)
    qdrant.create_collection(
        collection_name=COLECCION,
        vectors_config=models.VectorParams(size=len(vectores[0]), distance=models.Distance.COSINE),
    )
    qdrant.upsert(
        collection_name=COLECCION,
        points=[models.PointStruct(id=i, vector=v, payload=t)
                for i, (v, t) in enumerate(zip(vectores, trozos))],
    )
    print(f"✅ Indexados {len(trozos)} fragmentos de {os.path.basename(pdf_path)}.")
    return len(trozos)


def search_context(query: str, limite: int = 3) -> str:
    if not qdrant.collection_exists(COLECCION):
        return ""
    puntos = qdrant.query_points(
        collection_name=COLECCION, query=_vectorizar([query])[0], limit=limite
    ).points
    return "".join(
        f"[Fuente: {p.payload['source']}, Pag: {p.payload['page']}] {p.payload['text']}\n"
        for p in puntos
    )
