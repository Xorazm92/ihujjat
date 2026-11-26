"""Shablon dvigatellari uchun adapterlar (Strategy pattern).

Ikki xil manba bitta `DocumentTemplate` kontraktiga keltiriladi:

* LeaseTemplate — №2703 (yerto‘la ijarasi), bot ichidagi qo‘lda tayyorlangan lease.py
* SpecTemplate  — qolgan 668 ta yurxizmat.uz shabloni (template_engine.TemplateSpec)

Oldindan ko‘rish (preview) validatsiyasiz ishlaydi: to‘ldirilmagan yoki xato
maydonlar matnda belgilanadi (data-field atributi bilan), shuning uchun UI
foydalanuvchini aynan kerakli maydonga olib boradi. Barcha qiymatlar HTML-escape
qilinadi.
"""
from __future__ import annotations

import html as html_lib
import re
import threading
from collections import OrderedDict
from datetime import date
from typing import Mapping

from ..domain.errors import NotFound
from ..domain.models import (FieldGroup, Progress, Role, TemplateDescriptor,
                             TemplateField)

REQUIRED_MESSAGE = "Majburiy maydon."
CONTRACT_DATE_LABELS = {"шартнома тузилган сана", "шартнома тузилган вақт", "шартномани тузиш санаси"}


def _latin(text: str) -> str:
    from display_names import latin
    return latin(text)


def _slug(text: str, limit: int = 60) -> str:
    cleaned = re.sub(r"[^\w]+", "_", text, flags=re.UNICODE).strip("_")
    return (cleaned[:limit].rstrip("_") or "Hujjat")


def _today() -> str:
    return date.today().strftime("%d.%m.%Y")


def _classify(label: str) -> tuple[str, int | None]:
    """Asl (kirill) yorliq bo‘yicha maydon turi — TemplateSpec.validate bilan bir xil qoidalar."""
    low = label.lower()
    if "стир" in low:
        return "digits", 9
    if "мфо" in low or "окед" in low:
        return "digits", 5
    if re.search(r"ҳисоб\s*рақам|ҳисоб-рақам", low) and "банк номи" not in low and "жойлашган" not in low:
        return "digits", 20
    if "сана" in low:
        return "date", None
    return "text", None


class _BaseTemplate:
    """Umumiy mantiq: guruhlash, rollar, progress, avtoto‘ldirish."""

    doc_id: str
    title: str
    original_title: str
    source: str
    _raw_fields: list[dict]      # companies.mappings() uchun {'id','label',...}
    _fields: tuple[TemplateField, ...]

    # --- quyi klasslar implementatsiya qiladi ---
    def check_field(self, field_id: str, value: str) -> str:  # pragma: no cover - abstract
        raise NotImplementedError

    def _defaults(self) -> dict[str, str]:
        return {}

    # --- umumiy ---
    def _build_roles(self) -> tuple[tuple[Role, ...], dict[str, str]]:
        from companies import mappings
        groups = mappings(self._raw_fields)
        roles, owner = [], {}
        for role_id, group in groups.items():
            ids = tuple(group["fields"].keys())
            roles.append(Role(id=role_id, title=group["title"], fields=ids))
            for fid in ids:
                owner.setdefault(fid, role_id)
        return tuple(roles), owner

    def _finish_fields(self, fields: list[TemplateField]) -> None:
        roles, owner = self._build_roles()
        self._roles = roles
        self._fields = tuple(
            TemplateField(**{**f.to_dict(), "choices": f.choices, "group": f"role:{owner[f.id]}" if f.id in owner else "terms"})
            for f in fields)
        self._by_id = {f.id: f for f in self._fields}

    def describe(self) -> TemplateDescriptor:
        used = {f.group for f in self._fields}
        groups = [FieldGroup(id=f"role:{r.id}", title=r.title, role=r.id) for r in self._roles if f"role:{r.id}" in used]
        if "terms" in used:
            groups.append(FieldGroup(id="terms", title="Hujjat shartlari"))
        return TemplateDescriptor(id=self.doc_id, title=self.title, original_title=self.original_title,
                                  source=self.source, fields=self._fields, groups=tuple(groups),
                                  roles=self._roles, defaults=self._defaults())

    def check(self, answers: Mapping[str, str]) -> dict[str, str]:
        errors: dict[str, str] = {}
        for f in self._fields:
            value = str(answers.get(f.id) or "").strip()
            if not value:
                if not f.optional:
                    errors[f.id] = REQUIRED_MESSAGE
                continue
            try:
                self.check_field(f.id, value)
            except ValueError as error:
                errors[f.id] = str(error)
        return errors

    def progress(self, answers: Mapping[str, str]) -> Progress:
        filled = {f.id for f in self._fields if str(answers.get(f.id) or "").strip()}
        required = [f for f in self._fields if not f.optional]
        return Progress(required=len(required), filled_required=sum(f.id in filled for f in required),
                        total=len(self._fields), filled=len(filled))

    def autofill(self, company: Mapping[str, str], role: str) -> dict[str, str]:
        from companies import autofill
        data = dict(company)
        data.setdefault("stir", data.get("inn", ""))
        data.setdefault("bank_name", data.get("bank", ""))
        return autofill(self._raw_fields, data, role, self.check_field)

    @staticmethod
    def _clean(answers: Mapping[str, str]) -> dict[str, str]:
        return {str(k): str(v).strip() for k, v in answers.items() if v is not None}


class LeaseTemplate(_BaseTemplate):
    LABEL_KIND = {"2": ("date", None), "25": ("money", None), "28": ("money", None), "29": ("day", None)}

    def __init__(self, summary_title: str):
        import lease
        self._lease = lease
        self.doc_id = "2703"
        self.title = summary_title
        self.original_title = "Нотурар жойни ижарага бериш тўғрисида шартнома"
        self.source = "https://yurxizmat.uz/uz/document/2703"
        self._raw_fields = [dict(f) for f in lease.FIELDS]
        fields = []
        for f in lease.FIELDS:
            fid = f["id"]
            if fid in lease.NUMERIC:
                kind, digits = "digits", lease.NUMERIC[fid]
            else:
                kind, digits = self.LABEL_KIND.get(fid, ("text", None))
            choices: tuple[str, ...] = ()
            if fid == "30":
                kind, choices = "choice", ("Kiradi", "Kirmaydi")
            fields.append(TemplateField(id=fid, label=f["prompt"], original_label=f["label"], kind=kind,
                                        optional=fid in lease.OPTIONAL, digits=digits, choices=choices,
                                        hint="KK.OO.YYYY" if kind == "date" else ""))
        self._finish_fields(fields)

    def _defaults(self) -> dict[str, str]:
        return {"2": _today(), "4": "Toshkent"}

    def check_field(self, field_id: str, value: str) -> str:
        return self._lease.validate(field_id, value)

    def _values_for_preview(self, answers: Mapping[str, str]) -> tuple[dict[str, str], set[str], set[str]]:
        values, empty, invalid = {}, set(), set()
        for f in self._fields:
            raw = str(answers.get(f.id) or "").strip()
            if not raw:
                values[f.id] = "" if f.optional else f.label
                if not f.optional:
                    empty.add(f.id)
                continue
            try:
                values[f.id] = self.check_field(f.id, raw)
            except ValueError:
                values[f.id] = raw
                invalid.add(f.id)
        for target, origin in self._lease.ALIASES.items():
            values[target] = values.get(origin, "")
        return values, empty, invalid

    def preview_html(self, answers: Mapping[str, str]) -> str:
        values, empty, invalid = self._values_for_preview(self._clean(answers))
        aliases = self._lease.ALIASES

        def fill(text: str) -> str:
            out, pos = [], 0
            for match in re.finditer(r"\{\{(\d+)\}\}", text):
                out.append(html_lib.escape(text[pos:match.start()]))
                fid = aliases.get(match[1], match[1])
                state = "empty" if fid in empty else "invalid" if fid in invalid else "filled"
                out.append(f'<span class="v v-{state}" data-field="{fid}">{html_lib.escape(values.get(match[1], ""))}</span>')
                pos = match.end()
            out.append(html_lib.escape(text[pos:]))
            return "".join(out)

        parts = []
        for index, block in enumerate(self._lease.TEMPLATE["blocks"]):
            if block["type"] == "paragraph":
                if not block["text"].strip():
                    continue
                tag = "h2" if index == 0 else "p"  # sahifaning H1 i — hujjat nomi; ko‘rinishdagi sarlavha H2
                classes = " ".join(c for c in ("center" if block["center"] else "", "bold" if block["bold"] else "") if c)
                parts.append(f'<{tag} class="{classes}">{fill(block["text"])}</{tag}>')
            else:
                rows = "".join("<tr>" + "".join(f"<td>{fill(cell)}</td>" for cell in row) + "</tr>" for row in block["rows"])
                parts.append(f'<table class="doc-table">{rows}</table>')
        return "".join(parts)

    def render_docx(self, answers: Mapping[str, str]) -> tuple[bytes, str]:
        return self._lease.make_docx(self._clean(answers)), "Yertola_ijara_shartnomasi.docx"


class _PreviewSpec:
    """TemplateSpec.filled_tree() ni validatsiyasiz chaqirish uchun yupqa proksi (thread-safe)."""

    def __init__(self, spec, values: dict[str, str]):
        self._spec, self._values = spec, values

    def __getattr__(self, name):
        return getattr(self._spec, name)

    def values(self, _answers):
        return dict(self._values)


class SpecTemplate(_BaseTemplate):
    def __init__(self, spec, summary_title: str | None = None):
        self._spec = spec
        self.doc_id = spec.id
        self.original_title = spec.title
        self.title = summary_title or _latin(spec.title)
        self.source = spec.source
        self._raw_fields = [dict(f) for f in spec.fields]
        fields = []
        for f in spec.fields:
            original = f.get("label") or f.get("prompt") or f["id"]
            choices = tuple(f.get("choices") or ())
            kind, digits = ("choice", None) if choices else _classify(original)
            hint = f.get("hint", "") if not choices else ""
            if kind == "date" and not hint:
                hint = "KK.OO.YYYY"
            fields.append(TemplateField(id=f["id"], label=_latin(original), original_label=original, kind=kind,
                                        optional=f["id"] in spec.optional, digits=digits, choices=choices,
                                        hint=_latin(hint) if hint else ""))
        self._finish_fields(fields)

    def _defaults(self) -> dict[str, str]:
        return {f.id: _today() for f in self._fields if f.original_label.strip().lower() in CONTRACT_DATE_LABELS}

    def check_field(self, field_id: str, value: str) -> str:
        if field_id not in self._spec.by_id:
            raise ValueError("Noma'lum maydon.")
        return self._spec.validate(field_id, value)

    def preview_html(self, answers: Mapping[str, str]) -> str:
        from lxml import html as lxml_html
        from template_engine import MARKER
        answers = self._clean(answers)
        values, empty, invalid = {}, set(), set()
        for f in self._fields:
            raw = answers.get(f.id, "")
            if f.choices:
                canonical = {c.casefold(): c for c in f.choices}.get(raw.casefold())
                values[f.id] = canonical or f.choices[0]
                if not canonical:
                    empty.add(f.id)
                continue
            if not raw:
                values[f.id] = "" if f.optional else f"[{f.label}]"
                if not f.optional:
                    empty.add(f.id)
                continue
            try:
                values[f.id] = self.check_field(f.id, raw)
            except ValueError:
                values[f.id] = raw
                invalid.add(f.id)
        values.update({t: values.get(o, "") for t, o in self._spec.aliases.items()})
        try:
            tree = type(self._spec).filled_tree(_PreviewSpec(self._spec, values), answers)
        except Exception:
            tree = self._spec.tree()
            for element in tree.iter():
                match = MARKER.search(element.get("class", "") or "")
                if match:
                    for child in list(element):
                        element.remove(child)
                    element.text = values.get(match[1], "")
        for element in tree.iter():
            match = MARKER.search(element.get("class", "") or "")
            if not match:
                continue
            fid = self._spec.aliases.get(match[1], match[1])
            state = "empty" if fid in empty else "invalid" if fid in invalid else "filled"
            element.set("data-field", fid)
            element.set("class", f"{element.get('class', '')} v v-{state}".strip())
        for bad in tree.xpath(".//script | .//style | .//iframe | .//object"):
            bad.drop_tree()
        return lxml_html.tostring(tree, encoding="unicode")

    def render_docx(self, answers: Mapping[str, str]) -> tuple[bytes, str]:
        return self._spec.make_docx(self._clean(answers)), f"{_slug(self.title)}.docx"


def _paper(title: str, blocks: list[str]) -> str:
    return f'<h2 class="center bold">{html_lib.escape(title)}</h2>' + "".join(blocks)


def _value_span(fid: str, state: str, text: str) -> str:
    return f'<span class="v v-{state}" data-field="{html_lib.escape(fid)}">{html_lib.escape(text)}</span>'


def _states(template: "_BaseTemplate", answers: Mapping[str, str]) -> tuple[dict[str, str], dict[str, str]]:
    """Har maydon uchun (ko‘rsatiladigan qiymat, holat: empty/invalid/filled)."""
    values, states = {}, {}
    for f in template._fields:
        raw = str(answers.get(f.id) or "").strip()
        if not raw:
            values[f.id], states[f.id] = ("" if f.optional else f"[{f.label}]"), ("filled" if f.optional else "empty")
            continue
        try:
            values[f.id], states[f.id] = template.check_field(f.id, raw), "filled"
        except ValueError:
            values[f.id], states[f.id] = raw, "invalid"
    return values, states


class CustomTemplate(_BaseTemplate):
    """Admin Telegram bot yoki veb panel orqali yuklagan DOCX shablon ({{Maydon}} belgilari)."""

    def __init__(self, record: dict):
        from custom_templates import CustomSpec
        from display_names import display_title
        self._spec = CustomSpec(record)
        self._record = record
        self.doc_id = record["id"]
        self.original_title = record["title"]
        self.title = display_title(record["id"], record["title"]) or record["title"]
        self.source = ""
        self._raw_fields = [dict(f) for f in record["fields"]]
        fields = []
        for f in record["fields"]:
            label = f["label"]
            low = label.lower()
            kind, digits = "text", None
            if "stir" in low or "стир" in low or "inn" == low.strip():
                kind, digits = "digits", 9
            elif any(k in low for k in ("mfo", "мфо", "oked", "окед")):
                kind, digits = "digits", 5
            elif ("hisob raqam" in low or "ҳисоб рақам" in low) and "bank nom" not in low:
                kind, digits = "digits", 20
            elif "sana" in low or "сана" in low:
                kind = "date"
            fields.append(TemplateField(id=f["id"], label=_latin(label), original_label=label, kind=kind,
                                        optional=bool(f.get("optional")), digits=digits,
                                        hint="KK.OO.YYYY" if kind == "date" else ""))
        self._finish_fields(fields)

    def describe(self) -> TemplateDescriptor:
        base = super().describe()
        return TemplateDescriptor(**{**base.__dict__, "kind": "custom"})

    def check_field(self, field_id: str, value: str) -> str:
        if field_id not in self._spec.by_id:
            raise ValueError("Noma'lum maydon.")
        return self._spec.validate(field_id, value)

    def preview_html(self, answers: Mapping[str, str]) -> str:
        from custom_templates import MARKER
        values, states = _states(self, self._clean(answers))
        lookup = {f["label"].casefold(): f["id"] for f in self._record["fields"]}
        blocks = []
        for line in (self._record.get("full_text") or "").split("\n"):
            if not line.strip():
                continue
            out, pos = [], 0
            for match in MARKER.finditer(line):
                out.append(html_lib.escape(line[pos:match.start()]))
                label = " ".join(match[1].split()).removesuffix("?").strip().casefold()
                fid = lookup.get(label)
                out.append(_value_span(fid, states[fid], values[fid]) if fid else html_lib.escape(match[0]))
                pos = match.end()
            out.append(html_lib.escape(line[pos:]))
            blocks.append(f"<p>{''.join(out)}</p>")
        return "".join(blocks) or _paper(self.title, [])

    def render_docx(self, answers: Mapping[str, str]) -> tuple[bytes, str]:
        clean = self._clean(answers)
        return self._spec.make_docx(clean), f"{_slug(self.title)}.docx"


_SPECIAL_KINDS = {"r": "Buxgalteriya xizmatlari shartnomasi", "o": "Buxgalteriya hisobini qayta tiklash shartnomasi"}


class SpecialTemplate(_BaseTemplate):
    """Maxsus bo‘lim (ruxsat berilganlar uchun bepul) — xususiy shartnoma dvigateli.

    Tavsif/tekshiruv bazaga murojaat qilmaydi. Word yaratish (`make_for`) har doim joriy
    oqimning `Special` xizmati bilan chaqiriladi — ruxsat aynan o‘sha paytda tekshiriladi.
    """

    KINDS = _SPECIAL_KINDS

    def __init__(self, doc_id: str, service):
        from special import SpecialSpec
        if doc_id not in {"sp_r", "sp_o"}:
            raise NotFound("Hujjat topilmadi.")
        self._spec = SpecialSpec(service, doc_id)
        self.doc_id = doc_id
        self.title = self.KINDS[doc_id[-1]]
        self.original_title = self._spec.title
        self.source = ""
        self._raw_fields = [dict(f) for f in self._spec.fields]
        kinds = {"inn": ("digits", 9), "mfo": ("digits", 5), "account": ("digits", 20), "amount": ("money", None)}
        fields = []
        for f in self._spec.fields:
            kind, digits = kinds.get(f["id"], ("text", None))
            if f["id"] in {"contract_date", "start", "end", "restore_start", "restore_end", "work_start", "work_end"}:
                kind = "date"
            fields.append(TemplateField(id=f["id"], label=f["label"], original_label=f["label"], kind=kind,
                                        optional=f["id"] in self._spec.optional, digits=digits,
                                        hint="KK.OO.YYYY" if kind == "date" else "",
                                        group="role:customer" if f["id"] in CUSTOMER_FIELDS else "terms"))
        self._fields = tuple(fields)
        self._by_id = {f.id: f for f in self._fields}
        self._roles = (Role(id="customer", title="Buyurtmachi", fields=tuple(f.id for f in fields if f.group == "role:customer")),)
        self._issuers = tuple(self._spec.issuer_options())

    def describe(self) -> TemplateDescriptor:
        groups = (FieldGroup(id="role:customer", title="Buyurtmachi", role="customer"),
                  FieldGroup(id="terms", title="Shartnoma shartlari"))
        return TemplateDescriptor(id=self.doc_id, title=self.title, original_title=self.original_title,
                                  source="", fields=self._fields, groups=groups, roles=self._roles,
                                  defaults={"contract_date": _today()}, kind="special",
                                  issuers=tuple({"id": i["id"], "name": i["name"], "inn": i.get("inn", ""),
                                                 "director": i.get("director", "")} for i in self._issuers))

    def issuer_ids(self) -> set[str]:
        return {str(i["id"]) for i in self._issuers}

    def check_field(self, field_id: str, value: str) -> str:
        if field_id not in self._by_id:
            raise ValueError("Noma'lum maydon.")
        return self._spec.validate(field_id, value)

    def check(self, answers: Mapping[str, str]) -> dict[str, str]:
        errors = super().check(answers)
        if not errors:
            try:
                self._spec.validate_complete(self.normalized(answers))
            except ValueError as error:
                message = str(error)
                target = next((f.id for f in self._fields if message.startswith(f.label)), self._fields[-1].id)
                errors[target] = message
        return errors

    def normalized(self, answers: Mapping[str, str]) -> dict[str, str]:
        clean = self._clean(answers)
        out = {}
        for f in self._fields:
            raw = clean.get(f.id, "")
            out[f.id] = self.check_field(f.id, raw) if raw else ""
        return out

    def autofill(self, company: Mapping[str, str], role: str) -> dict[str, str]:
        source = {"name": company.get("name", ""), "inn": company.get("stir") or company.get("inn", ""),
                  "address": company.get("address", ""), "account": company.get("account", ""),
                  "bank": company.get("bank_name") or company.get("bank", ""), "mfo": company.get("mfo", ""),
                  "director": company.get("director", ""), "phone": company.get("phone", "")}
        filled = {}
        for key, value in source.items():
            value = str(value or "").strip()
            if not value or value == "-":
                continue
            try:
                filled[key] = self.check_field(key, value)
            except ValueError:
                continue
        return filled

    def preview_html(self, answers: Mapping[str, str], issuer: str = "") -> str:
        values, states = _states(self, self._clean(answers))
        chosen = next((i for i in self._issuers if str(i["id"]) == str(issuer)), None)
        rows = "".join(
            f"<tr><td>{html_lib.escape(f.label)}</td><td>{_value_span(f.id, states[f.id], values[f.id] or '—')}</td></tr>"
            for f in self._fields)
        intro = (f'<p class="center">Ijrochi: <b>{html_lib.escape(chosen["name"])}</b></p>' if chosen else
                 '<p class="center"><span class="v v-empty">[Ijrochi firmani tanlang]</span></p>')
        note = "<p>Yakuniy Word hujjat xususiy shablon bo‘yicha to‘liq matn, raqamlash va summa yozuvi bilan tayyorlanadi.</p>"
        return _paper(self.title, [intro, f'<table class="doc-table">{rows}</table>', note])

    def render_for(self, service, owner: int, key: str, issuer: str, answers: Mapping[str, str]) -> tuple[bytes, str]:
        from special import SpecialSpec
        spec = SpecialSpec(service, self.doc_id).for_issuer(str(issuer))
        data = spec.make_for(owner, key, self.normalized(answers))
        return data, f"{_slug(self.title)}.docx"

    def render_docx(self, answers: Mapping[str, str]) -> tuple[bytes, str]:
        raise ValueError("Maxsus shartnoma faqat ruxsat va ijrochi tanlangan holda yaratiladi.")


CUSTOMER_FIELDS = {"name", "inn", "address", "account", "bank", "mfo", "director", "phone"}


class TemplateRegistry:
    """TemplateRepository adapteri: LRU kesh bilan (shablonlar 30 MB atrofida)."""

    def __init__(self, title_lookup=None, capacity: int = 48, custom_lookup=None, special_service=None):
        self._titles = title_lookup or (lambda doc_id: None)
        self._custom = custom_lookup or (lambda doc_id: None)
        self._special = special_service      # faqat tavsif uchun (bazasiz) Special nusxasi
        self._cache: OrderedDict[str, _BaseTemplate] = OrderedDict()
        self._lock = threading.Lock()
        self._capacity = capacity

    def _load(self, doc_id: str) -> _BaseTemplate:
        if doc_id == "2703":
            return LeaseTemplate(self._titles(doc_id) or "Shirkat yerto‘lasini ijaraga berish")
        if doc_id in {"sp_r", "sp_o"}:
            if self._special is None:
                raise NotFound("Maxsus bo‘lim sozlanmagan.")
            try:
                return SpecialTemplate(doc_id, self._special())
            except (OSError, ValueError, KeyError):
                raise NotFound("Maxsus bo‘lim hozircha mavjud emas.") from None
        if re.fullmatch(r"[0-9]{16}", doc_id):
            record = self._custom(doc_id)
            if not record:
                raise NotFound("Shablon topilmadi.")
            return CustomTemplate(record)
        from template_engine import TemplateSpec
        if not re.fullmatch(r"[0-9]{1,6}", doc_id):
            raise NotFound("Hujjat topilmadi.")
        try:
            spec = TemplateSpec(doc_id)
        except FileNotFoundError:
            raise NotFound("Bu hujjat uchun shablon hali tayyor emas.") from None
        return SpecTemplate(spec, self._titles(doc_id))

    def get(self, doc_id: str) -> _BaseTemplate:
        doc_id = str(doc_id)
        with self._lock:
            if doc_id in self._cache:
                self._cache.move_to_end(doc_id)
                return self._cache[doc_id]
        template = self._load(doc_id)
        with self._lock:
            self._cache[doc_id] = template
            while len(self._cache) > self._capacity:
                self._cache.popitem(last=False)
        return template

    @staticmethod
    def metadata(doc_id: str) -> tuple[int, bool]:
        """Katalog uchun yengil ma'lumot: (maydonlar soni, tayyormi)."""
        if doc_id == "2703":
            import lease
            return len(lease.FIELDS), True
        from template_engine import TemplateSpec
        try:
            spec = TemplateSpec(doc_id)
        except (FileNotFoundError, ValueError):
            return 0, False
        return len(spec.fields), bool(spec.ready)
