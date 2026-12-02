"""Procesa consultas y ordena documentos con relevancia BM25 y PageRank."""

import os
import json
import time
from pathlib import Path
from typing import Dict, List, Any, Optional

from aplicacion.procesador_texto import TextProcessor

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_INDEX_PATH = str(PROJECT_ROOT / "datos" / "indice.json")

def _contains_phrase(field_tokens: List[str], query_tokens: List[str]) -> bool:
    phrase_length = len(query_tokens)
    return any(
        field_tokens[start:start + phrase_length] == query_tokens
        for start in range(len(field_tokens) - phrase_length + 1)
    )

class SearchEngine:
    """
    Motor de búsqueda en memoria con ranking híbrido:
      Score = alpha * relevancia_textual + (1 - alpha) * PageRank
    La relevancia textual combina BM25 con coincidencias en título y categoría.
    """

    def __init__(self, index_path: str = DEFAULT_INDEX_PATH):
        """
        Carga el índice invertido, metadatos y puntajes de PageRank en memoria una sola vez.

        :param index_path: Ruta al archivo JSON que contiene la estructura completa del índice.
        """
        self.index_path = index_path
        self.processor = TextProcessor()
        self.vocabularies: Dict[str, Dict[str, Any]] = {}
        self.doc_lengths: Dict[str, int] = {}
        self.pagerank_scores: Dict[str, float] = {}
        self.metadata: Dict[str, Dict[str, Any]] = {}
        self.total_docs: int = 0

        self._load_index()

    def _load_index(self) -> None:
        """Carga el índice desde el disco a memoria."""
        if not os.path.exists(self.index_path):
            raise FileNotFoundError(
                f"No se encontró el archivo de índice en '{self.index_path}'. "
                "Asegúrate de ejecutar 'python -m scripts.reconstruir_indice' previamente."
            )

        start_time = time.perf_counter()
        with open(self.index_path, "r", encoding="utf-8") as f:
            data = json.load(f)

        self.vocabularies = data.get("vocabularies", {})
        self.doc_lengths = data.get("doc_lengths", {})
        self.pagerank_scores = data.get("pagerank_scores", {})
        self.metadata = data.get("metadata", {})
        self.total_docs = len(self.doc_lengths)
        elapsed = (time.perf_counter() - start_time) * 1000

        print(
            f"[SearchEngine] Índice cargado en memoria ({self.total_docs} docs, "
            f"{len(self.vocabularies)} términos) en {elapsed:.2f} ms."
        )

    def search(
        self,
        query: str,
        top_k: int = 10,
        alpha: float = 0.8
    ) -> List[Dict[str, Any]]:
        """
        Ejecuta la búsqueda procesando la consulta y combinando BM25 con PageRank.

        :param query: Texto ingresado por el usuario.
        :param top_k: Número máximo de documentos a retornar.
        :param alpha: Ponderador entre relevancia textual (alpha) y autoridad PageRank (1 - alpha).
                      alpha = 1.0: solo BM25.
                      alpha = 0.0: solo PageRank.
                      alpha = 0.8 (default): BM25 al 80% y PageRank al 20%.
        :return: Lista ordenada de documentos con metadatos y puntajes detallados.
        """
        if not query or not query.strip():
            return []

        query_tokens = self.processor.process(query)
        if not query_tokens:
            return []

        query_terms = list(dict.fromkeys(query_tokens))
        query_term_set = set(query_terms)

        raw_bm25_scores: Dict[str, float] = {}
        matched_terms: Dict[str, set[str]] = {}

        for token in query_terms:
            term_entry = self.vocabularies.get(token)
            if not term_entry:
                continue

            for posting in term_entry.get("postings", []):
                doc_id = posting["doc_id"]
                weight = posting["weight"]
                raw_bm25_scores[doc_id] = raw_bm25_scores.get(doc_id, 0.0) + weight
                matched_terms.setdefault(doc_id, set()).add(token)

        if not raw_bm25_scores:
            return []

        max_bm25 = max(raw_bm25_scores.values())
        min_bm25 = min(raw_bm25_scores.values())
        score_range = max_bm25 - min_bm25

        normalized_bm25: Dict[str, float] = {}
        for doc_id, score in raw_bm25_scores.items():
            if score_range > 0:
                normalized_bm25[doc_id] = (score - min_bm25) / score_range
            else:
                normalized_bm25[doc_id] = 1.0

        scored_documents: List[Dict[str, Any]] = []

        for doc_id, bm25_norm in normalized_bm25.items():
            pr_score = self.pagerank_scores.get(doc_id, 0.0)

            doc_meta = self.metadata.get(doc_id, {})
            title = doc_meta.get("title", f"Documento {doc_id}")
            category = doc_meta.get("category", "")
            snippet = doc_meta.get("snippet", "")

            title_tokens = doc_meta.get("title_tokens")
            if not isinstance(title_tokens, list):
                title_tokens = self.processor.process(title)

            category_tokens = doc_meta.get("category_tokens")
            if not isinstance(category_tokens, list):
                category_tokens = self.processor.process(category)
            title_token_set = set(title_tokens)
            category_token_set = set(category_tokens)
            term_coverage = len(matched_terms[doc_id]) / len(query_terms)
            title_coverage = len(query_term_set & title_token_set) / len(query_terms)
            category_coverage = len(query_term_set & category_token_set) / len(query_terms)
            title_phrase_match = _contains_phrase(title_tokens, query_tokens)
            category_phrase_match = _contains_phrase(category_tokens, query_tokens)

            text_score = (
                0.45 * bm25_norm
                + 0.10 * term_coverage
                + 0.10 * title_coverage
                + 0.10 * category_coverage
                + 0.10 * title_phrase_match
                + 0.15 * category_phrase_match
            )
            final_score = (alpha * text_score) + ((1.0 - alpha) * pr_score)

            scored_documents.append({
                "doc_id": doc_id,
                "title": title,
                "título": title,
                "snippet": snippet,
                "score_bm25": round(raw_bm25_scores[doc_id], 4),
                "score_bm25_norm": round(bm25_norm, 4),
                "score_text": round(text_score, 4),
                "score_title_match": round(title_coverage, 4),
                "score_category_match": round(category_coverage, 4),
                "score_pagerank": round(pr_score, 6),
                "score_final": round(final_score, 5)
            })

        scored_documents.sort(
            key=lambda item: (item["score_final"], item["score_bm25"]),
            reverse=True
        )

        return scored_documents[:top_k]

if __name__ == "__main__":
    engine = SearchEngine()
    test_q = "redes neuronales y algoritmos"
    results = engine.search(test_q, top_k=5)
    print(f"\nResultados para: '{test_q}' (Top 5):")
    for r in results:
        print(f"[{r['doc_id']}] Final: {r['score_final']} (BM25: {r['score_bm25']}, PR: {r['score_pagerank']}) - {r['title']}")
