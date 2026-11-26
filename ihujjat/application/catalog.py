"""Katalog use-case'lari: toifalar daraxti va lotin/kirill qidiruv."""
from __future__ import annotations

import re

from ..domain.errors import NotFound
from ..domain.models import DocumentSummary
from ..domain.ports import CatalogPort

FEATURED = ("2703", "100", "25", "2649", "54", "2395", "1005")


class CatalogService:
    def __init__(self, catalog: CatalogPort):
        from search import match_word, normalize, tokens  # bot paketidagi normalizator
        self._catalog = catalog
        self._normalize, self._tokens, self._match = normalize, tokens, match_word
        self._version = None
        self._refresh()

    def _refresh(self) -> None:
        """Admin yangi shablon qo‘shsa, indeks qayta quriladi (manba versiyasi o‘zgarganda)."""
        sync = getattr(self._catalog, "sync", None)
        version = sync() if sync else 0
        if version == self._version:
            return
        docs = list(self._catalog.documents())
        self._index = {doc.id: set(self._tokens(doc.title)) | set(self._tokens(doc.original_title)) for doc in docs}
        self._ordered = sorted(docs, key=lambda d: (not d.ready, re.sub(r"^\W+", "", d.title).casefold()))
        self._version = version

    def tree(self) -> dict:
        self._refresh()
        nodes = [n.to_dict() for n in self._catalog.nodes()]
        return {"nodes": nodes, "roots": [n["id"] for n in nodes if n["parent"] is None],
                "total": len(self._index), "featured": [d for d in FEATURED if self._catalog.document(d)]}

    def get(self, doc_id: str) -> DocumentSummary:
        self._refresh()
        doc = self._catalog.document(doc_id)
        if not doc:
            raise NotFound("Hujjat topilmadi.")
        return doc

    def search(self, query: str = "", node: str = "", page: int = 1, limit: int = 24, sort: str = "") -> dict:
        self._refresh()
        page, limit = max(1, page), min(max(1, limit), 100)
        docs = [d for d in self._ordered if not node or d.node == node or d.node.startswith(node + ".")]
        query = (query or "").strip()
        if query:
            words = [w for w in self._tokens(query) if w]
            scored = []
            for doc in docs:
                score = 1000.0 if doc.id == query.lstrip("№# ") else 0.0
                if words:
                    hits = [self._match(w, self._index[doc.id], fuzzy=True) for w in words]
                    if all(hits):
                        score += sum(hits) * 10
                    elif score == 0 and sum(1 for h in hits if h) * 2 >= len(words) + 1:
                        score += sum(hits)
                if score:
                    scored.append((score, doc))
            scored.sort(key=lambda item: (-item[0], item[1].title))
            docs = [doc for _, doc in scored]
        if sort == "fields":
            docs = sorted(docs, key=lambda d: (not d.ready, d.fields_count))
        elif sort == "-fields":
            docs = sorted(docs, key=lambda d: (not d.ready, -d.fields_count))
        total = len(docs)
        start = (page - 1) * limit
        return {"items": [d.to_dict() for d in docs[start:start + limit]], "total": total,
                "page": page, "pages": max(1, -(-total // limit))}

    def leaf_nodes(self) -> list[dict]:
        nodes = getattr(self._catalog, "leaf_nodes", None)
        return nodes() if nodes else []

    def raw_nodes(self) -> dict:
        nodes = getattr(self._catalog, "raw_nodes", None)
        return nodes() if nodes else {}

    def all_documents(self) -> list[DocumentSummary]:
        self._refresh()
        return list(self._ordered)
