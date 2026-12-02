"""Calcula y normaliza PageRank para los documentos enlazados del corpus."""

import os
import json
import glob
from pathlib import Path
from typing import Dict, List, Optional
import networkx as nx

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CORPUS_DIR = str(PROJECT_ROOT / "datos" / "corpus")

class PageRankCalculator:
    """
    Construye y procesa el grafo dirigido de la web sintética para determinar
    el vector de probabilidad estacionario (PageRank) de cada documento.
    """

    def __init__(self, alpha: float = 0.85, max_iter: int = 100, tol: float = 1e-6):
        """
        :param alpha: Factor de amortiguamiento (damping factor), típicamente 0.85.
        :param max_iter: Número máximo de iteraciones para la convergencia de potencias.
        :param tol: Tolerancia de convergencia.
        """
        self.alpha = alpha
        self.max_iter = max_iter
        self.tol = tol
        self.graph = nx.DiGraph()
        self.scores: Dict[str, float] = {}

    def build_graph_from_docs(self, docs: List[Dict]) -> nx.DiGraph:
        """
        Construye el grafo dirigido a partir de una lista de diccionarios de documentos.

        :param docs: Lista de documentos con estructura {'id': str, 'outlinks': list[str], ...}
        :return: Instancia de networkx.DiGraph con los nodos y aristas añadidos.
        """
        self.graph.clear()

        doc_ids = {doc["id"] for doc in docs}
        for doc in docs:
            doc_id = doc["id"]
            self.graph.add_node(doc_id)

        for doc in docs:
            source_id = doc["id"]
            outlinks = doc.get("outlinks", [])
            for target_id in outlinks:
                if target_id != source_id and target_id in doc_ids:
                    self.graph.add_edge(source_id, target_id)

        return self.graph

    def build_graph_from_directory(self, docs_dir: str = DEFAULT_CORPUS_DIR) -> nx.DiGraph:
        """
        Lee todos los archivos .json en docs_dir y construye el grafo dirigido.

        :param docs_dir: Ruta al directorio que contiene los archivos JSON de los documentos.
        :return: Instancia de networkx.DiGraph.
        """
        json_pattern = os.path.join(docs_dir, "doc_*.json")
        file_paths = sorted(glob.glob(json_pattern))
        if not file_paths:
            raise FileNotFoundError(f"No se encontraron documentos JSON en '{docs_dir}'")

        docs = []
        for file_path in file_paths:
            with open(file_path, "r", encoding="utf-8") as f:
                docs.append(json.load(f))

        return self.build_graph_from_docs(docs)

    def compute_pagerank(self, normalize: bool = True) -> Dict[str, float]:
        """
        Calcula las puntuaciones de PageRank para todos los nodos en el grafo.

        :param normalize: Si es True, asegura que las puntuaciones estén escaladas entre 0 y 1.
        :return: Diccionario mapeando doc_id -> puntuación PageRank.
        """
        if self.graph.number_of_nodes() == 0:
            raise ValueError("El grafo está vacío. Debe cargarse antes de calcular PageRank.")

        raw_scores = nx.pagerank(
            self.graph,
            alpha=self.alpha,
            max_iter=self.max_iter,
            tol=self.tol
        )

        if normalize:
            max_score = max(raw_scores.values())
            min_score = min(raw_scores.values())
            range_score = (max_score - min_score) if (max_score - min_score) > 0 else 1.0

            self.scores = {
                doc_id: round((score - min_score) / range_score, 6)
                for doc_id, score in raw_scores.items()
            }
        else:
            self.scores = {
                doc_id: round(score, 6)
                for doc_id, score in raw_scores.items()
            }

        return self.scores

    def get_top_k(self, k: int = 5) -> List[tuple[str, float]]:
        """Retorna los k documentos con mayor puntuación de PageRank."""
        if not self.scores:
            self.compute_pagerank()
        sorted_scores = sorted(self.scores.items(), key=lambda item: item[1], reverse=True)
        return sorted_scores[:k]

if __name__ == "__main__":
    calc = PageRankCalculator()
    calc.build_graph_from_directory()
    scores = calc.compute_pagerank()
    print(f"Total nodos en el grafo: {calc.graph.number_of_nodes()}")
    print(f"Total aristas en el grafo: {calc.graph.number_of_edges()}")
    print("Top 5 documentos con mayor PageRank:")
    for doc_id, score in calc.get_top_k(5):
        print(f"  - {doc_id}: {score}")
