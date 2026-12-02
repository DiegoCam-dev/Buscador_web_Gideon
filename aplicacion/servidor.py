"""Expone la interfaz web y los endpoints de búsqueda y documentos con FastAPI."""

import json
import time
from pathlib import Path
from contextlib import asynccontextmanager

from fastapi import FastAPI, Query, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, HTMLResponse
import uvicorn

from aplicacion.motor_busqueda import SearchEngine

BASE_DIR = Path(__file__).resolve().parent.parent

engine: SearchEngine = None

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Ciclo de vida de la aplicación: inicializa el motor al arrancar y libera recursos al apagar."""
    global engine
    index_file = BASE_DIR / "datos" / "indice.json"
    print(f"[FastAPI] Inicializando motor de búsqueda desde {index_file}...")
    engine = SearchEngine(index_path=str(index_file))
    yield
    print("[FastAPI] Apagando servicio de búsqueda.")

app = FastAPI(
    title="Motor de Búsqueda Escolar - Google RI",
    description="API y Frontend de Recuperación de Información con ranking híbrido BM25 + PageRank",
    version="2.0.0",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/", response_class=FileResponse, tags=["Frontend"])
async def serve_home():
    """Sirve la interfaz gráfica desde el archivo ubicado en la raíz."""
    root_index = BASE_DIR / "index.html"
    if root_index.exists():
        return FileResponse(root_index, media_type="text/html")
    return HTMLResponse("<h2>Error: No se encontró index.html en la raíz del proyecto.</h2>", status_code=404)

@app.get("/style.css", tags=["Frontend"], include_in_schema=False)
@app.get("/estilos.css", tags=["Frontend"])
async def serve_style():
    """Sirve la hoja de estilo CSS ubicada en la raíz."""
    root_css = BASE_DIR / "estilos.css"
    if root_css.exists():
        return FileResponse(root_css, media_type="text/css")
    raise HTTPException(status_code=404, detail="estilos.css no encontrado")

@app.get("/app.js", tags=["Frontend"])
async def serve_app_js():
    """Sirve el script JavaScript ubicado en la raíz."""
    root_js = BASE_DIR / "app.js"
    if root_js.exists():
        return FileResponse(root_js, media_type="application/javascript")
    raise HTTPException(status_code=404, detail="app.js no encontrado")

@app.get("/logo.png", tags=["Frontend"])
async def serve_logo():
    """Sirve el logotipo desde la raíz del proyecto."""
    logo_file = BASE_DIR / "logo.png"
    if logo_file.exists():
        return FileResponse(logo_file, media_type="image/png")
    raise HTTPException(status_code=404, detail="logo.png no encontrado")

@app.get("/header.png", tags=["Frontend"])
async def serve_header_image():
    """Sirve la imagen de fondo del encabezado desde la raíz."""
    header_file = BASE_DIR / "header.png"
    if header_file.exists():
        return FileResponse(header_file, media_type="image/png")
    raise HTTPException(status_code=404, detail="header.png no encontrado")

@app.get("/footer.png", tags=["Frontend"])
async def serve_footer_image():
    """Sirve la imagen de fondo del pie desde la raíz."""
    footer_file = BASE_DIR / "footer.png"
    if footer_file.exists():
        return FileResponse(footer_file, media_type="image/png")
    raise HTTPException(status_code=404, detail="footer.png no encontrado")

@app.get("/api/status", tags=["General"])
async def status_endpoint():
    """Verifica el estado del servicio y métricas del corpus cargado en memoria."""
    return {
        "status": "online",
        "service": "Google RI - Motor de Búsqueda Escolar",
        "version": "2.0.0",
        "total_documents": engine.total_docs if engine else 0,
        "vocabulary_size": len(engine.vocabularies) if engine else 0,
        "documentation": "/docs"
    }

@app.get("/api/search", tags=["Búsqueda"])
async def search_endpoint(
    q: str = Query(
        ...,
        min_length=1,
        description="Término o frase de búsqueda en español",
        examples=["modelos de lenguaje"]
    ),
    top_k: int = Query(
        default=10,
        ge=1,
        le=100,
        description="Número de documentos principales a recuperar"
    ),
    alpha: float = Query(
        default=0.8,
        ge=0.0,
        le=1.0,
        description="Ponderación entre relevancia BM25 (alpha) y autoridad PageRank (1 - alpha)"
    )
):
    """
    Endpoint principal de búsqueda.
    Ejecuta el ranking ponderado sobre el índice invertido y el grafo de enlaces en milisegundos.
    """
    if engine is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="El motor de búsqueda aún no se ha inicializado."
        )

    start_time = time.perf_counter()
    results = engine.search(query=q, top_k=top_k, alpha=alpha)
    elapsed_ms = (time.perf_counter() - start_time) * 1000
    query_tokens = engine.processor.process(q)

    return {
        "query": q,
        "query_tokens": query_tokens,
        "total_results": len(results),
        "execution_time_ms": round(elapsed_ms, 3),
        "parameters": {
            "top_k": top_k,
            "alpha": alpha,
            "weight_bm25": alpha,
            "weight_pagerank": round(1.0 - alpha, 2)
        },
        "results": results
    }

@app.get("/api/doc/{doc_id}", tags=["Documentos"])
async def get_document(doc_id: str):
    """Retorna los datos completos de un documento a partir de su archivo JSON original."""
    doc_file = BASE_DIR / "datos" / "corpus" / f"{doc_id.lower()}.json"
    if not doc_file.exists():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Documento '{doc_id}' no encontrado en el corpus."
        )

    with open(doc_file, "r", encoding="utf-8") as f:
        data = json.load(f)

    data["word_count"] = len(data.get("content", "").split())
    data["pagerank_score"] = engine.pagerank_scores.get(doc_id.lower(), 0.0) if engine else 0.0
    return data

@app.get("/doc/{doc_id}", tags=["Frontend"])
async def view_document_page(doc_id: str):
    """Página de lectura limpia para visualizar un documento individual."""
    doc_file = BASE_DIR / "datos" / "corpus" / f"{doc_id.lower()}.json"
    if not doc_file.exists():
        raise HTTPException(status_code=404, detail="Documento no encontrado.")

    with open(doc_file, "r", encoding="utf-8") as f:
        data = json.load(f)

    outlinks_html = "".join([f'<a href="/doc/{out}" style="display:inline-block;margin:3px;padding:3px 8px;background:#e8f0fe;color:#1a73e8;border-radius:12px;text-decoration:none;">{out}</a>' for out in data.get("outlinks", [])])
    
    html = f"""<!DOCTYPE html>
    <html lang="es">
    <head>
      <meta charset="UTF-8">
      <title>{data.get('title')}</title>
      <style>
        body {{ font-family: -apple-system, Roboto, sans-serif; max-width: 800px; margin: 40px auto; padding: 0 20px; line-height: 1.7; color: #202124; }}
        h1 {{ font-size: 24px; color: #1a0dab; margin-bottom: 10px; }}
        .badge {{ background: #1a73e8; color: white; padding: 2px 8px; border-radius: 4px; font-size: 12px; }}
        .meta {{ color: #70757a; font-size: 14px; margin-bottom: 20px; }}
        .content {{ white-space: pre-line; background: #fafafa; padding: 20px; border-radius: 8px; border: 1px solid #eee; }}
        .outlinks {{ margin-top: 25px; padding: 15px; background: #f8f9fa; border-radius: 8px; }}
        a.back {{ display: inline-block; margin-bottom: 20px; color: #1a73e8; text-decoration: none; }}
      </style>
    </head>
    <body>
      <a href="/" class="back">&larr; Volver a Google RI</a>
      <div><span class="badge">{data.get('id').upper()}</span></div>
      <h1>{data.get('title')}</h1>
      <div class="meta">Total de palabras: {len(data.get('content','').split()):,} &bull; Enlaces salientes: {len(data.get('outlinks', []))}</div>
      <div class="content">{data.get('content')}</div>
      <div class="outlinks">
        <strong>Enlaces salientes en el grafo:</strong><br>
        {outlinks_html}
      </div>
    </body>
    </html>
    """
    return HTMLResponse(content=html)

if __name__ == "__main__":
    print("Iniciando servidor de búsqueda en http://0.0.0.0:8000 ...")
    uvicorn.run("aplicacion.servidor:app", host="0.0.0.0", port=8000, reload=False)
