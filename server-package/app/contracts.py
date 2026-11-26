"""Jonli brauzerdan olingan katalog va shablon holatlari."""
import json
from pathlib import Path
from display_names import PAGE_SIZE, present_documents, number_rows
from template_engine import TemplateSpec
SOURCE = "https://yurxizmat.uz/uz/category/for-juridical-contracts"
TITLES = [
    "Noturar joyni ijaraga berish to‘g‘risida shartnoma",
    "Sanitar tozalash bo‘yicha ixtisoslashtirilgan korxonalar bilan yuridik tashkilotlar o‘rtasida maishiy chiqindilarni to‘plash va olib chiqib ketish xizmatlari ko‘rsatishga oid shartnoma",
    "Qishloq xo‘jaligi kooperativi (shirkat xo‘jaligi) tomonidan yer uchastkasini uzoq muddatga olish bo‘yicha ijara shartnomasi",
    "Mol-mulkni garovga qo‘yish shartnomasi (yuridik shaxslar)",
    "Tayyorlovchi tomonidan qishloq xo‘jalik mahsulotlarini xarid qilish to‘g‘risidagi kontraktatsiya shartnomasi",
    "Qishloq xo‘jalik mahsulotlari yetishtiruvchilarga mineral o‘g‘itlar yetkazib berish to‘g‘risidagi shartnoma",
    "Suv xo‘jaligi foydalanuvchi tashkilotlari hamda sanoat va energetika korxonalari o‘rtasida tuziladigan texnik suv yetkazib berish to‘g‘risida shartnoma",
    "Yuridik shaxs bilan tuzilgan kredit shartnomasi",
    "Shartnoma (Investitsiya kiritish to‘g‘risida)",
    "Telekommunikatsiya xizmatlari ko‘rsatish shartnomasi",
    "Zakalat to‘g‘risidagi kelishuv",
    "Bino inshootning oldi-sotdi shartnomasi",
    "Elektr energiya shartnomasi (ulgurji iste’molchilar uchun)",
    "Chakana oldi-sotdi shartnomasi",
    "Pullik tibbiy yordam ko‘rsatish to‘g‘risida shartnoma",
    "Mol-mulkni ishonchli boshqarish shartnomasi",
    "Ilmiy tekshirish, tajriba konstruktorlik va texnologik ishlar pudrati",
    "Franshizing shartnomasi",
    "Fermer xo‘jaligi va to‘qimachilik sanoati korxonasi o‘rtasidagi shartnoma namunasi",
    "Yuridik shaxslar uchun mikroqarz shartnomasi",
]
DOCUMENTS = json.loads((Path(__file__).parent / "legal_catalog.json").read_text(encoding="utf8"))["documents"]
TITLES = [TITLES[i] if i < len(TITLES) else d["title"] for i, d in enumerate(DOCUMENTS)]
DOCUMENTS = present_documents(DOCUMENTS)
TITLES = [d["title"] for d in DOCUMENTS]


def list_view(page=0):
    if not 0 <= page < (len(TITLES) + PAGE_SIZE - 1) // PAGE_SIZE:
        raise ValueError("Noto‘g‘ri sahifa")
    start = page * PAGE_SIZE
    visible = TITLES[start:start + PAGE_SIZE]
    text = "Shartnomalar → Yuridik shaxslarga oid shartnomalar\n\n"
    text += "\n\n".join(str(start + i + 1) + ". " + title for i, title in enumerate(visible))
    total_pages = (len(TITLES) + PAGE_SIZE - 1) // PAGE_SIZE
    text += f"\n\nSahifa {page + 1}/{total_pages} · Jami {len(TITLES)} ta shartnoma.\nRaqamli tugmani bosib shartnomani tanlang."
    rows = [[{"text": str(start + i + 1), "callback_data": f"contract:{start + i}"}
             for i in range(len(visible))]]
    rows = number_rows(rows[0]) if rows and rows[0] else []
    navigation = []
    if page:
        navigation.append({"text": "◀️ Oldingi", "callback_data": f"legalpage:{page - 1}"})
    if start + PAGE_SIZE < len(TITLES):
        navigation.append({"text": "Keyingi ▶️", "callback_data": f"legalpage:{page + 1}"})
    rows.append(navigation)
    rows.append([{"text": "⬅️ Shartnomalar", "callback_data": "section:contracts"},
                 {"text": "🏠 Asosiy menyu", "callback_data": "home"}])
    return text, {"inline_keyboard": rows}


def contract_view(index):
    if not 0 <= index < len(TITLES):
        raise ValueError("Noto‘g‘ri shartnoma")
    doc = DOCUMENTS[index]
    spec = TemplateSpec(doc["id"])
    if index == 0:
        description = "Bu namuna uy-joy mulkdorlari shirkati tomonidan ko‘p qavatli uy yerto‘lasini ijaraga berish uchun."
    elif spec.ready:
        description = "Matn va savollar saytdagi namunadan olingan. Namunaning qo‘llanish shartlarini tekshirib to‘ldiring."
    else:
        description = "Maxsus tanlovli shartlar hali moslashtirilmoqda. Hozircha saytdagi manbani ochishingiz mumkin."
    text = TITLES[index] + "\n\n" + description
    url = doc["source"]
    start_data = "lease:start" if index == 0 else "doc:start:" + doc["id"]
    return text, {"inline_keyboard": ([
        [{"text": "📝 Shartnomani to‘ldirish", "callback_data": start_data}],
    ] if spec.ready else []) + [
        [{"text": "⬅️ Ro‘yxatga qaytish", "callback_data": f"legalpage:{index // PAGE_SIZE}"}],
        [{"text": "🏠 Asosiy menyu", "callback_data": "home"}],
    ]}
