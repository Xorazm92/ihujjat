# Modullarni ulash shartnomasi

Python 3.10+, python-docx (lxml uning bog‘liqligi).
Asosiy botda `api(method, **payload)` va `send_document(chat_id, bytes, filename)` bor.
Callback tasdiqlashni asosiy bot bir marta bajaradi.

`LeaseFlow` birinchi shartnomani ishlatadi; `LegalFlow` qolgan JSON shablonlarni
umumiy mexanizmga ulaydi. Bot har bir update uchun ularning `handle(update)`
metodlarini tekshiradi. `True` update bajarilganini, `False` keyingi handlerga
o‘tish kerakligini anglatadi.

Ikkinchi Codex moduliga ajratilgan callback prefiksi `re:`.
Ko‘chmas mulk bo‘limi hozir shu loyihadagi `estate.py` bilan ulangan va `re:`
prefiksini ishlatadi. Boshqa Codex ham shu bo‘limni yozgan bo‘lsa, modullarni
solishtirib bittasini tanlash kerak; ikkalasini bir vaqtda shu prefiksga ulamang.
Bu botning mavjud prefikslari: `section:`, `contract:`, `legalpage:`, `lease:`, `doc:`.
Ko‘chmas mulk bo‘limiga kirish: `section:contracts.1`.
Ko‘chmas mulk katalogi: `estate_catalog.json`; savol-javob umumiy `LegalFlow`
orqali `doc:start:<id>` bilan boshlanadi, sessiyalar ikki bo‘lim uchun bir xil
dispatcherda boshqariladi. Har bir shablon `templates/legal_<id>.json`da.
Qaytish: `section:contracts`, `home`.

Yangi hujjat uchun har safar yangi Telegram yoki Word kodi yozish shart emas:
JSON shablon, maydonlar va kerakli maxsus tekshiruvlar qo‘shiladi.
Tanlovli yoki murakkab shartlar mavjud bo‘lsa, ular alohida moslashtiriladi.
Hech bir handler boshqa modulning /cancel yoki /start buyrug‘ini yutib yubormasin.

Avtotransport: `section:contracts.2`, `auto.py`, `auto_catalog.json`.
Callback prefiksi `auto:page:<n>` va `auto:contract:<id>`; savol-javob
`doc:start:<id>` orqali mavjud LegalFlow bilan boshlanadi.

Mahsulot/xizmatlar: `section:contracts.3`, `services.py`, `services_catalog.json`.
Prefikslar: `svc:page:<n>` va `svc:contract:<id>`, savol-javob `doc:start:<id>`.
Katalogdagi `unavailable` hujjatlar to‘ldirish tugmasisiz ko‘rsatiladi.

Boshqa shartnomalar: `section:contracts.4`, `other.py`, `other_catalog.json`,
`oth:page:<n>`, `oth:contract:<id>` va mavjud `doc:start:<id>` oqimi.

Kelishuvlar: `section:contracts.5`, `agreements.py`, `agreements_catalog.json`,
`agr:page:<n>`, `agr:contract:<id>` va umumiy `doc:start:<id>`.

Bitimlar: `section:contracts.6`, `deals.py`, `deals_catalog.json`,
`deal:page:<n>`, `deal:contract:<id>` va umumiy `doc:start:<id>`.

Ishonchnomalar: `section:contracts.7`, `powers.py`, `powers_catalog.json`,
`poa:page:<n>`, `poa:contract:<id>` va umumiy `doc:start:<id>`.

Yuridik shaxslar arizalari: `section:applications.0`, `applications_legal.py`,
`applications_legal_catalog.json`, `apl:page:<n>`, `apl:contract:<id>`,
umumiy `doc:start:<id>`. JSONdagi `output_prefix` yakuniy fayl nomini belgilaydi.

Jismoniy shaxslar arizalari: `section:applications.1`, `applications_individual.py`,
`applications_individual_catalog.json`, `api:page:<n>`, `api:contract:<id>`,
umumiy `doc:start:<id>`. Fayllar `Ariza_<id>.docx`.

Bolalar hujjatlari: `section:applications.2`, `applications_kids.py`,
`applications_kids_catalog.json`, `kid:page:<n>`, `kid:contract:<id>`,
umumiy `doc:start:<id>`. JSON `output_prefix` hujjat turini fayl nomida beradi.

Iltimosnomalar: `section:applications.3`, `petitions.py`, `petitions_catalog.json`,
`pet:page:<n>`, `pet:contract:<id>` va umumiy `doc:start:<id>`.

Shaxsiy tarkib arizalari: `section:personnel.0`, `personnel_applications.py`,
`personnel_applications_catalog.json`, `pa:page:<n>`, `pa:contract:<id>`,
umumiy `doc:start:<id>`. `output_prefix` Ariza yoki Buyruq.

Bildirgilar: `section:personnel.1`, `notifications.py`, `notifications_catalog.json`,
`nt:page:<n>`, `nt:contract:<id>` va umumiy `doc:start:<id>`.

Buyruqlar: `section:personnel.2`, `commands.py`, `commands_catalog.json`,
`ord:page:<n>`, `ord:contract:<id>` va umumiy `doc:start:<id>`.

Dalolatnomalar: `section:personnel.3`, `acts.py`, `acts_catalog.json`,
`act:page:<n>`, `act:contract:<id>` va umumiy `doc:start:<id>`.

Shaxsiy tarkib kelishuv/shartnomalari: `section:personnel.4`,
`personnel_agreements.py`, `personnel_agreements_catalog.json`,
`pag:page:<n>`, `pag:contract:<id>` va umumiy `doc:start:<id>`.

Shaxsiy tarkib boshqa hujjatlari: `section:personnel.5`, `personnel_other.py`,
`personnel_other_catalog.json`, `po:page:<n>`, `po:contract:<id>` va umumiy
`doc:start:<id>`. Fayl nomi `output_prefix` bilan belgilanadi.

Notarial meros arizalari: `section:notarial.0.0`, `notarial_inheritance.py`,
`notarial_inheritance_catalog.json`, `ni:page:<n>`, `ni:contract:<id>`,
umumiy `doc:start:<id>`; ro‘yxatdan qaytish `section:notarial.0`.

Notarial ko‘chmas mulk arizalari: `section:notarial.0.1`,
`notarial_registration.py`, `notarial_registration_catalog.json`,
`nr:page:<n>`, `nr:contract:<id>` va umumiy `doc:start:<id>`.

Qolgan 41 bo‘lim: bulk.py va bulk_catalog.json; section_view avval bulk.SECTIONS ni tekshiradi. Callbacklar bulk:page:<node>:<page>, bulk:doc:<node>:<id>, doc:start:<id>. all_catalog.json yagona noyob ro‘yxat. conditional_radio_supported shox maydonlarini saqlaydi; omitted_radio_questions va empty_radio_options faqat manbada aniq qayd etilgan holatlar uchun.

Qidiruv: search.py dagi SearchIndex va SearchFlow. Bot.search barcha 61 leaf katalogni mavjud module.contract_view orqali bog‘laydi. 670 noyob ID, bo‘lim yo‘llari, JSON full_text mahalliy indekslanadi. Callbacklar search va srch:<nonce>:page|doc:<number>; callback ichida foydalanuvchi so‘rovi yo‘q. SearchFlow asosiy marshrutlardan oldin ishlaydi, faol to‘ldirishni almashtirmaydi. Natija kartochkalari o‘z modulidagi tayyor generator va cheklovlarni saqlaydi.

Profil: CompanyStore owner=private chat id bilan SQLite CRUD; ProfileFlow qo‘shish/tahrirlash/tasdiqlab o‘chirish. TestBot alohida :memory: baza ishlatadi. LeaseFlow company → company_role → question → review oqimini qo‘llaydi. Autoto‘ldirish faqat source field label orqali rol/key aniq bo‘lsa; mappings va autofill companies.py da. Ma’lumotlar sessiya boshlanganda nusxalanadi. Back avtomatik maydonlarni chetlab o‘tadi, Edit esa barcha maydonlarga ochiq. Baza distributivdan tashqarida.

Menyu v2: documents callback 6 hujjat kategoriyasini 2 ustunda ochadi. main_menu role parametrlariga qarab admin/owner tugmalarini ko‘rsatadi. accounts.py: AccountStore mavjud companies SQLite ulanishida personal_profiles, administrators, access_settings jadvallarini qo‘shadi. AccountFlow har bir privileged callback va staged tasdiqda identity(private chat + sender ID) va role ni qayta tekshiradi; owner faqat mahalliy setup orqali bog‘lanadi. Telegramdan owner self-assignment yo‘q.

Admin uploads: TemplateUpload is routed before Account/Profile/Search/Legal flows, checks identity + is_admin on every step. CustomStore persists DOCX BLOB and field metadata in existing runtime database. Placeholder parser scans Word paragraphs/tables/header/footer/footnote/endnote runs; replacement is right-to-left without rebuilding run/style/table parts. CustomSpec uses LeaseFlow and firm mapping. Bot.refresh_custom_search extends base index per instance; uploaded documents get numeric IDs and appear in combined cat:<node>:page|doc:<value> catalogs. Drafts need publish confirmation. No executable template code or inferred legal text.

Archive: generated_documents transactional storage stores immutable DOCX BLOB + input/firm snapshots, stable request_key unique per owner, HJ-year-seq ID. LeaseFlow generates once per confirmation and calls ArchiveService.finish before delivering. ArchiveFlow is routed first, enforces private sender identity and row.owner on every history/file action. Channel binding/queue retries are owner-only. Archived channel and message IDs are pinned per receipt. Unknown uploads require explicit retry; unknown user delivery does not automatically fall back and duplicate. Local payloads and DB excluded from ZIP.
