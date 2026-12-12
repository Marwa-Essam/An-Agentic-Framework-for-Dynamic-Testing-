"""Retrieval step of RAG.

KeywordRetriever : dependency-free baseline (token overlap) - used by default.
ChromaRetriever  : the real thing (sentence-transformers + ChromaDB). Install the optional
                   requirements and use  --retriever chroma  to switch.
"""
import re
from core.schemas import Endpoint


def _tok(s: str) -> set:
    return set(re.findall(r"[a-z]+", s.lower()))


class KeywordRetriever:
    name = "keyword"

    def __init__(self, endpoints: list):
        self.endpoints = endpoints

    def retrieve(self, query: str, k: int) -> list:
        q = _tok(query)
        scored = sorted(self.endpoints,
                        key=lambda e: len(q & _tok(f"{e.method} {e.path} {e.summary}")), reverse=True)
        return scored[:k]


class ChromaRetriever:
    name = "chroma"

    def __init__(self, endpoints: list):
        import chromadb
        from chromadb.utils import embedding_functions
        ef = embedding_functions.SentenceTransformerEmbeddingFunction("all-MiniLM-L6-v2")
        self.endpoints = {e.id: e for e in endpoints}
        self.col = chromadb.Client().create_collection("endpoints", embedding_function=ef)
        self.col.add(ids=list(self.endpoints), documents=[e.as_chunk(rich=False) for e in endpoints])

    def retrieve(self, query: str, k: int) -> list:
        res = self.col.query(query_texts=[query], n_results=k)
        return [self.endpoints[i] for i in res["ids"][0]]
