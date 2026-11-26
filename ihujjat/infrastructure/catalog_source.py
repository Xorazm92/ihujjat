"""Katalog adapteri: yurxizmat.uz rasmiy toifalar daraxti (bot modullaridan).

Kalit so‘z bo‘yicha taxmin qilish o‘rniga, har bir hujjat bot menyusidagi aniq
bo‘limga (masalan, contracts.1 — Ko‘chmas mulk) bog‘lanadi.
"""
from __future__ import annotations

import importlib
import threading
import time
from typing import Callable, Iterable

from ..domain.models import CatalogNode, DocumentSummary

# bot.py dagi SECTIONS bilan bir xil (bot modulini to‘liq yuklamaslik uchun takrorlangan)
SECTIONS = {
    "contracts": "Shartnomalar",
    "applications": "Arizalar",
    "personnel": "Shaxsiy tarkibga oid hujjatlar",
    "notarial": "Notarial hujjatlar",
    "court": "Sudga oid hujjatlar",
    "corporate": "Korporativ hujjatlar",
}

# bot.search_index() dagi bog‘lanishlar
MODULE_NODES = [
    ("contracts.0", "contracts"), ("contracts.1", "estate"), ("contracts.2", "auto"),
    ("contracts.3", "services"), ("contracts.4", "other"), ("contracts.5", "agreements"),
    ("contracts.6", "deals"), ("contracts.7", "powers"), ("applications.0", "applications_legal"),
    ("applications.1", "applications_individual"), ("applications.2", "applications_kids"),
    ("applications.3", "petitions"), ("personnel.0", "personnel_applications"),
    ("personnel.1", "notifications"), ("personnel.2", "commands"), ("personnel.3", "acts"),
    ("personnel.4", "personnel_agreements"), ("personnel.5", "personnel_other"),
    ("notarial.0.0", "notarial_inheritance"), ("notarial.0.1", "notarial_registration"),
]

TemplateMeta = Callable[[str], tuple[int, bool]]  # doc_id -> (maydonlar soni, tayyormi)


class YurxizmatCatalog:
    def __init__(self, template_meta: TemplateMeta):
        from catalog import build_nodes
        from display_names import display_title, latin
        raw_nodes = build_nodes(SECTIONS)
        self._docs: dict[str, DocumentSummary] = {}

        def add(node: str, items: Iterable[dict]) -> None:
            section = node.split(".")[0]
            for item in items:
                doc_id = str(item["id"])
                if doc_id in self._docs:
                    continue
                original = item.get("original_title") or item["title"]
                count, ready = template_meta(doc_id)
                self._docs[doc_id] = DocumentSummary(
                    id=doc_id, title=display_title(doc_id, original) or latin(original),
                    original_title=original, node=node, section=section,
                    source=item.get("source") or f"https://yurxizmat.uz/uz/document/{doc_id}",
                    fields_count=count, ready=ready)

        for node, module_name in MODULE_NODES:
            add(node, importlib.import_module(module_name).DOCUMENTS)
        bulk = importlib.import_module("bulk")
        for node, section in bulk.SECTIONS.items():
            add(node, section["documents"])

        self._raw_nodes = raw_nodes
        self._base = dict(self._docs)
        self._custom_provider: Callable[[], list[dict]] | None = None
        self._custom_key: tuple = ()
        self._checked = 0.0
        self._lock = threading.Lock()
        self.version = 0
        self._rebuild()

    def _rebuild(self) -> None:
        counts: dict[str, int] = {}
        for doc in self._docs.values():
            parts = doc.node.split(".")
            for depth in range(1, len(parts) + 1):
                key = ".".join(parts[:depth])
                counts[key] = counts.get(key, 0) + 1
        self._nodes = {
            ident: CatalogNode(id=ident, title=node["title"], parent=node["parent"],
                               children=tuple(c for c in node["children"] if counts.get(c)),
                               count=counts.get(ident, 0))
            for ident, node in self._raw_nodes.items() if counts.get(ident)
        }
        self.version += 1

    # --- admin yuklagan shablonlar (bot yoki veb orqali) ---
    def attach_custom(self, provider: Callable[[], list[dict]], ttl: float = 10.0) -> None:
        self._custom_provider, self._ttl = provider, ttl
        self.sync(force=True)

    def raw_nodes(self) -> dict:
        return self._raw_nodes

    def leaf_nodes(self) -> list[dict]:
        """Yangi shablon joylashi mumkin bo‘lgan oxirgi bo‘limlar (to‘liq yo‘l bilan)."""
        out = []
        for ident, node in self._raw_nodes.items():
            if node["children"]:
                continue
            path, current = [], ident
            while current is not None:
                path.append(self._raw_nodes[current]["title"])
                current = self._raw_nodes[current]["parent"]
            out.append({"id": ident, "path": " → ".join(reversed(path))})
        return out

    def sync(self, force: bool = False) -> int:
        if self._custom_provider is None:
            return self.version
        now = time.monotonic()
        if not force and now - self._checked < self._ttl:
            return self.version
        with self._lock:
            self._checked = now
            try:
                records = self._custom_provider()
            except Exception:  # baza band bo‘lsa — keyingi safar
                return self.version
            key = tuple((r["id"], r["node"], r["title"], len(r["fields"])) for r in records)
            if key == self._custom_key:
                return self.version
            from display_names import display_title
            docs = dict(self._base)
            for r in records:
                if r["node"] not in self._raw_nodes or self._raw_nodes[r["node"]]["children"]:
                    continue
                docs[r["id"]] = DocumentSummary(
                    id=r["id"], title=display_title(r["id"], r["title"]) or r["title"], original_title=r["title"],
                    node=r["node"], section=r["node"].split(".")[0], source="", fields_count=len(r["fields"]),
                    ready=True)
            self._docs, self._custom_key = docs, key
            self._rebuild()
            return self.version

    def nodes(self) -> Iterable[CatalogNode]:
        return self._nodes.values()

    def documents(self) -> Iterable[DocumentSummary]:
        return self._docs.values()

    def document(self, doc_id: str) -> DocumentSummary | None:
        return self._docs.get(str(doc_id))
