"""Yurxizmat.uz menyusi asosida, 2026-10-14 kuni tekshirilgan toifalar.

Faqat menyu tuzilishi; hujjat shablonlari hali qo‘shilmagan.
Manba: https://yurxizmat.uz/uz/category/contracts
"""

TREE = {
    "contracts": [
        "Yuridik shaxslarga oid shartnomalar",
        "Ko‘chmas mulkka oid shartnomalar",
        "Avtotransportlarga oid shartnomalar",
        "Mahsulot sotish, xizmat ko‘rsatish (ishlarni bajarish) shartnomalari",
        "Boshqa turdagi shartnomalar", "Kelishuvlar", "Bitimlar", "Ishonchnomalar",
    ],
    "applications": [
        "Yuridik shaxslarga oid arizalar", "Jismoniy shaxslarga oid arizalar",
        "Bolalarga oid arizalar", "Iltimosnomalar",
    ],
    "personnel": [
        "Arizalar", "Bildirgilar", "Buyruqlar", "Dalolatnomalar",
        "Kelishuvlar va shartnomalar", "Boshqa turdagi hujjatlar",
    ],
    "notarial": [
        ("Arizalar", [
            "Meros va vasiyatnoma bo‘yicha", "Ko‘chmas mulkni rasmiylashtirish bo‘yicha",
            "Avtotransport vositasini rasmiylashtirish bo‘yicha",
            "Nikoh va oila masalalari bo‘yicha", "Boshqa turdagi arizalar",
            "Ariza yuzasidan xabarnomalar va farmoyishlar",
        ]),
        "Vasiyatnomalar", "Ishonchnomalar",
        ("Shartnomalar", [
            "Ayirboshlash shartnomasi", "Garov shartnomasi", "Ijara shartnomasi",
            "Ipoteka shartnomasi", "Qarz shartnomasi", "Merosga oid shartnomalar",
            "Renta shartnomasi", "Hadya shartnomasi",
            "Oilaviy munosabatlar bo‘yicha shartnomalar",
            ("Oldi-sotdi shartnomasi", [
                "Ko‘chmas mulk oldi-sotdi shartnomasi",
                "Avtotransport vositasini oldi-sotdi shartnomasi",
                "Boshqa shartnomalar", "Oldi-sotdi shartnomasini tasdiqlash yozuvlari",
                "Oldi-sotdi shartnomasini bekor qilish yozuvlari",
            ]),
            "Boshqa turdagi shartnomalar",
        ]),
    ],
    "court": [
        ("Da’vo arizalar", [
            "Mehnat nizolari bo‘yicha", "Uy-joy nizolari bo‘yicha",
            "Nikoh, aliment va boshqa oilaviy nizolar bo‘yicha",
            "Zarar yetkazishdan kelib chiqadigan nizolar bo‘yicha",
            "Meros, vasiyatnoma bo‘yicha", "Avtotransport vositasi nizolari bo‘yicha",
            "Boshqa nizolar bo‘yicha",
        ]),
        ("Arizalar", [
            "Sud hujjatlaridan nusxa berish bo‘yicha",
            "Da’vo talablariga aniqlik kiritish, o‘zgartirish kiritish va voz kechish bo‘yicha",
            "Da’voni ta’minlash choralari va xatlash bo‘yicha",
            "Sudda ishlarni ko‘rib chiqish, ish yuritishni tugatish va tiklash bo‘yicha",
            "Sud qarorining ijrosi bo‘yicha", "Boshqa nizolar bo‘yicha",
        ]),
        "Appellyatsiya, kassatsiya shikoyatlari", "Bayonnomalar", "Iltimosnomalar",
    ],
    "corporate": [
        "Talabnomalar", "Ustavlar", "Dalolatnomalar va bayonnomalar", "Boshqa hujjatlar",
    ],
}


def build_nodes(sections):
    nodes = {}

    def add(node_id, title, parent, items):
        children = []
        nodes[node_id] = {"title": title, "parent": parent, "children": children}
        for index, item in enumerate(items):
            child_id = node_id + "." + str(index)
            child_title, nested = item if isinstance(item, tuple) else (item, [])
            children.append(child_id)
            add(child_id, child_title, node_id, nested)

    for key, title in sections.items():
        add(key, title, None, TREE[key])
    return nodes
