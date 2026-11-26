"""Rekvizit matnini (soliq.uz, my.gov.uz, orginfo nusxasi) firma maydonlariga ajratish."""
from __future__ import annotations

from ..domain.errors import ValidationFailed

# requisites.parse_requisites kalitlari → firma (companies.FIELDS) kalitlari
KEY_MAP = {"name": "name", "inn": "stir", "address": "address", "director": "director",
           "phone": "phone", "bank": "bank_name", "account": "account", "mfo": "mfo"}


class LegacyRequisiteParser:
    def parse(self, text: str) -> tuple[dict[str, str], list[str]]:
        from requisites import parse_requisites
        try:
            values, warnings = parse_requisites(text)
        except ValueError as error:
            raise ValidationFailed(str(error), {"text": str(error)}) from None
        company = {KEY_MAP[k]: v for k, v in values.items() if k in KEY_MAP and v}
        return company, list(warnings)
