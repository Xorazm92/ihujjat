"""Ishonchli proksi siyosati: mijoz IP manzili va `X-Forwarded-*` sarlavhalarini qachon ishonish mumkin.

Audit topilmasi (H1): server localhost'dan kelgan har qanday so‘rovda mijoz yuborgan `CF-Connecting-IP` /
`X-Forwarded-For` ga ishonardi — HTTPS proksi ortida esa HAMMA so‘rov localhost'dan keladi, shuning uchun
soxta sarlavha bilan barcha IP cheklovlarini aylanib o‘tish mumkin edi.

Qoidalar:
* Forwarding sarlavhalariga FAQAT ulanish aniq sozlangan ishonchli proksidan (`WEB_TRUSTED_PROXIES`) kelganda ishoniladi.
  Aks holda ular so‘rovdan butunlay olib tashlanadi (Secure cookie, HSTS, CSRF va canonical ham ularga tayanmaydi).
* `X-Forwarded-For` o‘ngdan chapga o‘qiladi: ishonchli proksilar o‘tkazib yuboriladi, birinchi ishonchsiz manzil — mijoz.
  Mijoz chap tomonga qo‘shgan soxta qiymatlar hech qachon tanlanmaydi.
* Bitta qiymatli sarlavhalar (`X-Real-IP`, `CF-Connecting-IP`) faqat `WEB_CLIENT_IP_HEADER` bilan aniq tanlanganda.
* Noto‘g‘ri (malformed) zanjir → proksining o‘z manzili ishlatiladi (soxta qiymat emas).
"""
from __future__ import annotations

import ipaddress
from collections.abc import Iterable

FORWARDING_HEADERS = ("forwarded", "x-forwarded-for", "x-forwarded-host", "x-forwarded-proto", "x-forwarded-port",
                      "x-real-ip", "cf-connecting-ip", "true-client-ip", "x-client-ip")
CLIENT_HEADERS = {"x-forwarded-for", "x-real-ip", "cf-connecting-ip"}
MAX_CHAIN = 20


def _parse_ip(value: str) -> ipaddress._BaseAddress | None:
    value = value.strip()
    if value.startswith("[") and "]" in value:          # [IPv6]:port
        value = value[1:value.index("]")]
    elif value.count(":") == 1:                          # IPv4:port
        value = value.split(":", 1)[0]
    try:
        return ipaddress.ip_address(value)
    except ValueError:
        return None


class ProxyPolicy:
    def __init__(self, trusted: Iterable[str] = ("127.0.0.1/32", "::1/128"), client_header: str = "x-forwarded-for"):
        self.networks = []
        for item in trusted:
            item = item.strip()
            if item:
                self.networks.append(ipaddress.ip_network(item, strict=False))   # noto‘g‘ri sozlama — ishga tushishda xato
        header = (client_header or "x-forwarded-for").strip().lower()
        if header not in CLIENT_HEADERS:
            raise ValueError(f"WEB_CLIENT_IP_HEADER qo‘llab-quvvatlanmaydi: {client_header}")
        self.client_header = header

    @classmethod
    def from_settings(cls, settings) -> "ProxyPolicy":
        return cls(settings.trusted_proxies.split(","), settings.client_ip_header)

    def is_trusted(self, ip: str) -> bool:
        address = _parse_ip(ip)
        return address is not None and any(address in network for network in self.networks)

    def sanitize(self, peer: str, headers: dict[str, str]) -> dict[str, str]:
        """Ishonchsiz ulanishdan kelgan forwarding sarlavhalarini olib tashlaydi."""
        if self.is_trusted(peer):
            return headers
        return {k: v for k, v in headers.items() if k not in FORWARDING_HEADERS}

    def client_ip(self, peer: str, headers: dict[str, str]) -> str:
        if not self.is_trusted(peer):
            return peer
        raw = headers.get(self.client_header, "")
        if not raw:
            return peer
        if self.client_header != "x-forwarded-for":
            address = _parse_ip(raw)
            return str(address) if address is not None and "," not in raw else peer
        chain = [part for part in raw.split(",")]
        if len(chain) > MAX_CHAIN:
            return peer
        parsed = [_parse_ip(part) for part in chain]
        if any(p is None for p in parsed):
            return peer                                   # malformed zanjir — ishonilmaydi
        for address in reversed(parsed):
            if not any(address in network for network in self.networks):
                return str(address)
        return str(parsed[0])
