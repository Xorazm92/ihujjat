"""Domen modellari: o‘zgarmas dataclass'lar, faqat ma'lumot va oddiy qoidalar."""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Literal

FieldKind = Literal["text", "digits", "date", "money", "day", "choice"]


@dataclass(frozen=True)
class CatalogNode:
    id: str
    title: str
    parent: str | None
    children: tuple[str, ...]
    count: int = 0

    def to_dict(self) -> dict:
        return {**asdict(self), "children": list(self.children)}


@dataclass(frozen=True)
class DocumentSummary:
    id: str
    title: str
    original_title: str
    node: str
    section: str
    source: str
    fields_count: int
    ready: bool

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass(frozen=True)
class TemplateField:
    id: str
    label: str
    original_label: str
    kind: FieldKind = "text"
    optional: bool = False
    digits: int | None = None
    choices: tuple[str, ...] = ()
    hint: str = ""
    group: str = "terms"

    def to_dict(self) -> dict:
        return {**asdict(self), "choices": list(self.choices)}


@dataclass(frozen=True)
class FieldGroup:
    id: str
    title: str
    role: str | None = None

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass(frozen=True)
class Role:
    id: str
    title: str
    fields: tuple[str, ...]

    def to_dict(self) -> dict:
        return {"id": self.id, "title": self.title, "fields": list(self.fields)}


@dataclass(frozen=True)
class TemplateDescriptor:
    id: str
    title: str
    original_title: str
    source: str
    fields: tuple[TemplateField, ...]
    groups: tuple[FieldGroup, ...]
    roles: tuple[Role, ...]
    defaults: dict[str, str] = field(default_factory=dict)
    kind: str = "standard"                 # standard | special | custom
    issuers: tuple[dict, ...] = ()         # maxsus shartnomalar: ijrochi firmalar

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "title": self.title,
            "original_title": self.original_title,
            "source": self.source,
            "fields": [f.to_dict() for f in self.fields],
            "groups": [g.to_dict() for g in self.groups],
            "roles": [r.to_dict() for r in self.roles],
            "defaults": dict(self.defaults),
            "kind": self.kind,
            "issuers": [dict(i) for i in self.issuers],
        }


@dataclass(frozen=True)
class Progress:
    required: int
    filled_required: int
    total: int
    filled: int

    @property
    def percent(self) -> int:
        return 100 if not self.required else round(self.filled_required * 100 / self.required)

    def to_dict(self) -> dict:
        return {**asdict(self), "percent": self.percent}


@dataclass(frozen=True)
class Wallet:
    balance: int
    free_left: int
    available: int
    price: int
    free_total: int = 100          # dastlabki bepul hujjatlar soni (pricing.FREE_DOCUMENTS)

    @property
    def next_cost(self) -> int:
        return 0 if self.free_left > 0 else self.price

    @property
    def can_generate(self) -> bool:
        return self.free_left > 0 or self.available >= self.price

    def to_dict(self) -> dict:
        return {**asdict(self), "next_cost": self.next_cost, "can_generate": self.can_generate}


@dataclass(frozen=True)
class ArchivedDocument:
    seq: int
    document_id: str
    title: str
    template_id: str
    filename: str
    created_at: str
    archived: bool = False
    paid: bool = True          # False — hujjat yozuvi bor, lekin to‘lov hisobdan o‘tmagan (yuklashdan oldin to‘lanadi)

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass(frozen=True)
class User:
    """Saytdagi foydalanuvchi = Telegram foydalanuvchisi (bot bilan bitta hisob)."""

    id: int
    name: str
    is_owner: bool = False

    def to_dict(self) -> dict:
        return asdict(self)
