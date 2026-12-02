"""Reconstruye PageRank y el índice BM25, y valida una consulta de prueba."""

import os
import time
from pathlib import Path

from aplicacion.calculador_pagerank import PageRankCalculator
from aplicacion.constructor_indice import InvertedIndexBuilder
from aplicacion.motor_busqueda import SearchEngine

PROJECT_ROOT = Path(__file__).resolve().parent.parent
CORPUS_DIR = PROJECT_ROOT / "datos" / "corpus"
INDEX_PATH = PROJECT_ROOT / "datos" / "indice.json"

def main():
    total_start = time.perf_counter()
    print("=" * 80)
    print("   RECONSTRUCCIÓN DE ÍNDICE DESDE EL CORPUS FIJO")
    print("=" * 80)

    docs_dir = str(CORPUS_DIR)
    index_path = str(INDEX_PATH)

    if not os.path.isdir(docs_dir):
        raise FileNotFoundError(
            f"No se encontró el corpus fijo en '{docs_dir}'. "
            "Restaura los documentos antes de reconstruir el índice."
        )
    document_count = sum(
        1 for filename in os.listdir(docs_dir)
        if filename.startswith("doc_") and filename.endswith(".json")
    )
    if document_count == 0:
        raise FileNotFoundError(
            f"No se encontraron documentos doc_*.json en '{docs_dir}'. "
            "El corpus fijo debe estar disponible antes de reconstruir el índice."
        )

    print(f"\nCorpus fijo detectado: {document_count:,} documentos.")
    print("No se modificarán los archivos de datos/corpus/.")

    print("\n[Paso 1/3] Modelando el grafo y calculando PageRank...")
    pr_start = time.perf_counter()
    pr_calculator = PageRankCalculator(alpha=0.85)
    pr_calculator.build_graph_from_directory(docs_dir)
    pagerank_scores = pr_calculator.compute_pagerank(normalize=True)
    pr_elapsed = time.perf_counter() - pr_start
    print(f"      [OK] PageRank finalizado en {pr_elapsed:.4f} s:")
    print(f"        - Nodos (documentos): {pr_calculator.graph.number_of_nodes():,}")
    print(f"        - Aristas (enlaces salientes): {pr_calculator.graph.number_of_edges():,}")

    print("\n[Paso 2/3] Construyendo el índice invertido BM25...")
    idx_start = time.perf_counter()
    builder = InvertedIndexBuilder(weight_model="bm25", k1=1.5, b=0.75)
    builder.build_from_directory(docs_dir, pagerank_scores=pagerank_scores)
    builder.save_index(index_path, indent=2)
    idx_elapsed = time.perf_counter() - idx_start

    file_size_mb = os.path.getsize(index_path) / (1024 * 1024)
    total_elapsed = time.perf_counter() - total_start

    print("\n" + "=" * 80)
    print("                    MÉTRICAS DEL CORPUS Y RECONSTRUCCIÓN")
    print("=" * 80)
    print(f"  * Total de documentos procesados:       {builder.total_docs:,}")
    print(f"  * Tamaño del vocabulario único (stems): {builder.vocabulary_size:,} términos")
    print(f"  * Longitud promedio de documentos:      {builder.avg_doc_length:.2f} tokens")
    print(f"  * Aristas de hipervínculos modeladas:   {pr_calculator.graph.number_of_edges():,}")
    print(f"  * Tamaño de 'datos/indice.json':        {file_size_mb:.2f} MB")
    print(f"  * Tiempo total de procesamiento:        {total_elapsed:.2f} segundos")
    print("=" * 80)

    print("\n>>> EJECUTANDO CONSULTA DE VALIDACIÓN POST-RECONSTRUCCIÓN <<<\n")
    engine = SearchEngine(index_path=index_path)
    test_query = "redes neuronales y transformadores"
    start_q = time.perf_counter()
    results = engine.search(test_query, top_k=5, alpha=0.8)
    q_elapsed = (time.perf_counter() - start_q) * 1000

    print(f"Consulta: '{test_query}' ({q_elapsed:.2f} ms | BM25=80%, PageRank=20%):")
    for rank, r in enumerate(results, start=1):
        print(f"  {rank}. [{r['doc_id']}] Final: {r['score_final']:.4f} | BM25: {r['score_bm25']:.2f} | PR: {r['score_pagerank']:.4f}")
        print(f"     Título: \"{r['title']}\"")
        print(f"     Snippet: \"{r['snippet'][:90]}...\"\n")

    print("[OK] Índice reconstruido desde el corpus existente y validado exitosamente.")

if __name__ == "__main__":
    main()
