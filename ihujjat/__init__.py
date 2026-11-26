"""iHujjat platformasi — yuridik hujjatlar va FinCo media studiyasi.

Arxitektura: Hexagonal (Ports & Adapters).

    domain/          sof modellar, xatolar va portlar (interfeyslar) — tashqi bog‘liqliksiz
    application/     use-case servislari: biznes jarayonlari faqat portlar orqali ishlaydi
    infrastructure/  adapterlar: SQLite, bot modullari (shablon dvigateli, billing, arxiv)
    interfaces/http/ HTTP adapter: router, controllerlar, statik SPA
    ops/             jarayonlar supervizori (start/stop/status)
    bootstrap.py     composition root — barcha bog‘liqliklar shu yerda ulanadi
"""

__version__ = "3.0.0"
