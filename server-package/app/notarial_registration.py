"""Ko‘chmas mulkni rasmiylashtirish bo‘yicha bo‘limi. Savol-javob uchun umumiy LegalFlow ishlatiladi."""
import json
from pathlib import Path
from display_names import PAGE_SIZE, present_documents, number_rows
from template_engine import TemplateSpec

DOCUMENTS = json.loads((Path(__file__).parent / 'notarial_registration_catalog.json').read_text(encoding='utf8'))['documents']
DOCUMENTS = present_documents(DOCUMENTS)
BY_ID = {document['id']: document for document in DOCUMENTS}


def list_view(page=0):
    count = (len(DOCUMENTS) + PAGE_SIZE - 1) // PAGE_SIZE
    if not 0 <= page < count:
        raise ValueError('Noto‘g‘ri sahifa')
    start = page * PAGE_SIZE
    visible = DOCUMENTS[start:start + PAGE_SIZE]
    text = 'Notarial hujjatlar → Arizalar → Ko‘chmas mulkni rasmiylashtirish bo‘yicha\n\n'
    text += '\n\n'.join(f"{start + i + 1}. {document['title']}" for i, document in enumerate(visible))
    text += f'\n\nSahifa {page + 1}/{count} · Jami {len(DOCUMENTS)} ta hujjat.\nHujjat raqamini tanlang.'
    rows = [[{'text': str(start + i + 1), 'callback_data': 'nr:contract:' + document['id']}
             for i, document in enumerate(visible)]]
    rows = number_rows(rows[0]) if rows and rows[0] else []
    navigation = []
    if page:
        navigation.append({'text': '◀️ Oldingi', 'callback_data': f'nr:page:{page - 1}'})
    if page + 1 < count:
        navigation.append({'text': 'Keyingi ▶️', 'callback_data': f'nr:page:{page + 1}'})
    if navigation:
        rows.append(navigation)
    rows.append([{'text': '⬅️ Notarial arizalar', 'callback_data': 'section:notarial.0'},
                 {'text': '🏠 Asosiy menyu', 'callback_data': 'home'}])
    return text, {'inline_keyboard': rows}


def contract_view(document_id):
    if document_id not in BY_ID:
        raise ValueError('Noto‘g‘ri hujjat')
    document = BY_ID[document_id]
    spec = None if document.get('unavailable') else TemplateSpec(document_id)
    index = DOCUMENTS.index(document)
    text = document['title'] + '\n\nNamunaning nomi va qo‘llanish shartlariga mos ma’lumotlarni kiriting. Matn saytdagi namunadan olinadi.'
    rows = []
    if spec is not None and spec.ready:
        rows.append([{'text': '📝 Arizani to‘ldirish', 'callback_data': 'doc:start:' + document_id}])
    else:
        text += '\n' + document.get('unavailable', 'Maxsus shartlari hali moslashtirilmagan.')
    if spec is not None and spec.unused_fields:
        text += '\n\nManba formasidagi ayrim maydonlar preview matniga ulanmagan. Matn shu holatda saqlangan.'
    rows.extend([
        [{'text': '⬅️ Ro‘yxatga qaytish', 'callback_data': f'nr:page:{index // PAGE_SIZE}'}],
        [{'text': '🏠 Asosiy menyu', 'callback_data': 'home'}],
    ])
    return text, {'inline_keyboard': rows}
