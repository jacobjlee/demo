import os
from typing import List, Optional

from app.extensions import db
from app.models.catalog import CatalogItem


def _catalog_to_text(ci: CatalogItem) -> str:
    return (
        f"sku={ci.sku} name={ci.name} category={ci.category or ''} "
        f"brand={ci.brand or ''} color={ci.color or ''} price={float(ci.price or 0)} "
        f"stock={ci.stock}"
    )


class SimpleCatalogRetriever:
    """SQL-only fallback retriever when vector store is unavailable.
    Performs naive LIKE filters based on query keywords.
    """

    def __init__(self, limit: int = 50):
        self.limit = limit

    def invoke(self, query: str) -> List[dict]:
        q = CatalogItem.query
        # Lightweight keyword filters
        for kw in [k.strip() for k in query.split() if k.strip()]:
            like = f"%{kw}%"
            q = q.filter(
                (CatalogItem.name.ilike(like))
                | (CatalogItem.category.ilike(like))
                | (CatalogItem.brand.ilike(like))
                | (CatalogItem.color.ilike(like))
            )
        q = q.filter(CatalogItem.stock > 0).limit(self.limit)
        rows = [
            dict(
                sku=x.sku,
                name=x.name,
                category=x.category or "",
                color=x.color,
                price=float(x.price or 0),
            )
            for x in q.all()
        ]
        if os.getenv("AGENT_DEBUG", "false").lower() in {"1", "true", "yes"}:
            print(f"[RAG] SQL retriever returned {len(rows)} items")
        return rows


def build_vectorstore_if_possible() -> Optional[object]:
    """Attempt to build a FAISS vector store from CatalogItem.
    Returns the vector store object or None if unavailable (no key/lib).
    """
    try:
        from langchain_community.vectorstores import FAISS
        from langchain_openai import OpenAIEmbeddings

        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            return None

        items = CatalogItem.query.filter(CatalogItem.stock > 0).limit(5000).all()
        texts = [_catalog_to_text(ci) for ci in items]
        metadatas = [
            dict(
                sku=ci.sku,
                name=ci.name,
                category=ci.category or "",
                color=ci.color,
                price=float(ci.price or 0),
            )
            for ci in items
        ]
        embeddings = OpenAIEmbeddings(model="text-embedding-3-small")
        store = FAISS.from_texts(texts, embedding=embeddings, metadatas=metadatas)
        if os.getenv("AGENT_DEBUG", "false").lower() in {"1", "true", "yes"}:
            print(f"[RAG] Built FAISS store with {len(texts)} items (OpenAI embeddings)")
        return store
    except Exception:
        if os.getenv("AGENT_DEBUG", "false").lower() in {"1", "true", "yes"}:
            print("[RAG] Vector store unavailable; falling back to SQL retriever")
        return None


def get_catalog_retriever() -> object:
    """Return a retriever-like object with .invoke(query)->List[dict].
    Prefers FAISS+OpenAI embeddings; falls back to SQL-only retriever.
    """
    vs = build_vectorstore_if_possible()
    if vs is None:
        return SimpleCatalogRetriever()

    class _VSRetriever:
        def __init__(self, store):
            self.store = store

        def invoke(self, query: str) -> List[dict]:
            docs = self.store.similarity_search(query, k=20)
            results = []
            for d in docs:
                m = d.metadata or {}
                if {"name", "category", "price"}.issubset(set(m.keys())):
                    results.append(
                        dict(
                            sku=m.get("sku"),
                            name=m["name"],
                            category=m["category"],
                            color=m.get("color"),
                            price=float(m["price"]),
                        )
                    )
            return results

    return _VSRetriever(vs)


