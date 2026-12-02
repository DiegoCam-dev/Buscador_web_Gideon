"""Construye y guarda el índice invertido BM25 o TF-IDF a partir del corpus."""

import os
import json
import glob
import math
from pathlib import Path
from typing import Dict, List, Any, Optional
from collections import Counter

import numpy as np

from aplicacion.procesador_texto import TextProcessor

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CORPUS_DIR = str(PROJECT_ROOT / "datos" / "corpus")
DEFAULT_INDEX_PATH = str(PROJECT_ROOT / "datos" / "indice.json")

class InvertedIndexBuilder:
    """
    Construye y gestiona la estructura de Índice Invertido para el corpus documental.
    Soporta ponderaciones BM25 y TF-IDF, integrando metadatos y puntuaciones PageRank.
    """

    def __init__(
        self,
        weight_model: str = "bm25",
        k1: float = 1.5,
        b: float = 0.75,
        processor: Optional[TextProcessor] = None
    ):
        """
        :param weight_model: Modelo de ponderación a emplear ('bm25' o 'tfidf').
        :param k1: Parámetro de saturación de frecuencia de término en BM25 (default 1.5).
        :param b: Parámetro de normalización por longitud de documento en BM25 (default 0.75).
        :param processor: Instancia de TextProcessor para normalización y stemming.
        """
        self.weight_model = weight_model.lower()
        self.k1 = k1
        self.b = b
        self.processor = processor or TextProcessor()

        self.index: Dict[str, Any] = {
            "vocabularies": {},
            "doc_lengths": {},
            "pagerank_scores": {},
            "metadata": {}
        }
        self.avg_doc_length: float = 0.0
        self.total_docs: int = 0

    def build_from_directory(
        self,
        docs_dir: str = DEFAULT_CORPUS_DIR,
        pagerank_scores: Optional[Dict[str, float]] = None
    ) -> Dict[str, Any]:
        """
        Lee y procesa todos los documentos de `docs_dir`, construyendo el índice invertido.

        :param docs_dir: Directorio con los archivos .json generados.
        :param pagerank_scores: Diccionario opcional de scores de PageRank {doc_id: score}.
        :return: Estructura del índice invertido completo.
        """
        json_pattern = os.path.join(docs_dir, "doc_*.json")
        file_paths = sorted(glob.glob(json_pattern))
        if not file_paths:
            raise FileNotFoundError(f"No se encontraron documentos JSON en '{docs_dir}'")

        docs = []
        for file_path in file_paths:
            with open(file_path, "r", encoding="utf-8") as f:
                docs.append(json.load(f))

        return self.build_from_docs(docs, pagerank_scores)

    def build_from_docs(
        self,
        docs: List[Dict[str, Any]],
        pagerank_scores: Optional[Dict[str, float]] = None
    ) -> Dict[str, Any]:
        """
        Construye el índice invertido a partir de una lista de documentos en memoria.
        """
        self.total_docs = len(docs)
        if self.total_docs == 0:
            raise ValueError("La lista de documentos está vacía.")

        self.index["pagerank_scores"] = pagerank_scores or {}

        doc_term_freqs: Dict[str, Counter] = {}
        document_frequencies: Counter = Counter()
        lengths: Dict[str, int] = {}
        metadata_dict: Dict[str, Dict[str, Any]] = {}

        for doc in docs:
            doc_id = doc["id"]
            title = doc.get("title", "")
            category = doc.get("category", "")
            raw_content = doc.get("content", "")

            snippet = raw_content[:150].strip().replace("\n", " ") + "..."

            metadata_dict[doc_id] = {
                "title": title,
                "category": category,
                "snippet": snippet,
                "title_tokens": self.processor.process(title),
                "category_tokens": self.processor.process(category)
            }

            full_text = f"{title} {raw_content}"
            tokens = self.processor.process(full_text)
            lengths[doc_id] = len(tokens)

            tf_counter = Counter(tokens)
            doc_term_freqs[doc_id] = tf_counter

            for term in tf_counter.keys():
                document_frequencies[term] += 1

        self.index["doc_lengths"] = lengths
        self.index["metadata"] = metadata_dict

        lengths_array = np.array(list(lengths.values()), dtype=np.float64)
        self.avg_doc_length = float(np.mean(lengths_array)) if len(lengths_array) > 0 else 0.0

        vocabularies: Dict[str, Dict[str, Any]] = {}
        n_docs = self.total_docs

        for term, df in document_frequencies.items():
            if self.weight_model == "bm25":
                idf = math.log(1.0 + (n_docs - df + 0.5) / (df + 0.5))
            else:
                idf = math.log((n_docs / (df + 1e-9))) + 1.0

            vocabularies[term] = {
                "idf": round(idf, 5),
                "postings": []
            }

        for doc_id, tf_counter in doc_term_freqs.items():
            doc_len = lengths[doc_id]

            for term, tf in tf_counter.items():
                idf_val = vocabularies[term]["idf"]

                if self.weight_model == "bm25":
                    numerator = tf * (self.k1 + 1.0)
                    denominator = tf + self.k1 * (1.0 - self.b + self.b * (doc_len / self.avg_doc_length))
                    weight = idf_val * (numerator / denominator)
                else:
                    weight = (1.0 + math.log(tf)) * idf_val

                vocabularies[term]["postings"].append({
                    "doc_id": doc_id,
                    "tf": tf,
                    "weight": round(float(weight), 5)
                })

        for term_data in vocabularies.values():
            term_data["postings"].sort(key=lambda p: p["doc_id"])

        self.index["vocabularies"] = vocabularies
        return self.index

    def save_index(self, output_path: str = DEFAULT_INDEX_PATH, indent: Optional[int] = 2) -> None:
        """
        Serializa y almacena el índice en un archivo JSON en disco.

        :param output_path: Ruta destino para guardar el índice JSON.
        :param indent: Nivel de indentación en JSON (2 para legible, None para compacto).
        """
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(self.index, f, ensure_ascii=False, indent=indent)

    def get_posting_list(self, term: str) -> List[Dict[str, Any]]:
        """
        Retorna la lista de posteo de un término (aplicando stemming previamente).
        """
        stemmed_tokens = self.processor.process(term)
        if not stemmed_tokens:
            return []
        stemmed_term = stemmed_tokens[0]
        term_entry = self.index["vocabularies"].get(stemmed_term)
        return term_entry["postings"] if term_entry else []

    @property
    def vocabulary_size(self) -> int:
        """Cantidad de términos únicos en el vocabulario."""
        return len(self.index["vocabularies"])

if __name__ == "__main__":
    builder = InvertedIndexBuilder(weight_model="bm25")
    builder.build_from_directory()
    print(f"Total términos únicos en el vocabulario: {builder.vocabulary_size}")
    print(f"Longitud promedio de documentos (tokens): {builder.avg_doc_length:.2f}")
