"""Qolgan katalog bo‘limlari uchun yagona menyu adapteri."""
import json
from pathlib import Path
from display_names import PAGE_SIZE, present_documents, number_rows
from template_engine import TemplateSpec
SECTIONS={s['node']:s for s in json.loads((Path(__file__).parent/'bulk_catalog.json').read_text(encoding='utf8'))['sections']}
for section in SECTIONS.values():section['documents']=present_documents(section['documents'])
def list_view(node,page=0):
    section=SECTIONS[node];docs=section['documents'];count=max(1,(len(docs)+PAGE_SIZE-1)//PAGE_SIZE)
    if not 0<=page<count:raise ValueError('Noto‘g‘ri sahifa')
    visible=docs[page*PAGE_SIZE:page*PAGE_SIZE+PAGE_SIZE]
    text=section['title']+'\n\n'
    text+='\n\n'.join(f"{page*PAGE_SIZE+i+1}. {d['title']}" for i,d in enumerate(visible))
    text+=f'\n\nSahifa {page+1}/{count} · Jami {len(docs)} ta hujjat.' if docs else 'Joriy manba katalogida hujjat topilmadi.'
    rows=[[{'text':str(page*PAGE_SIZE+i+1),'callback_data':f"bulk:doc:{node}:{d['id']}"} for i,d in enumerate(visible)]] if visible else []
    rows=number_rows(rows[0]) if rows else []
    nav=[]
    if page:nav.append({'text':'◀️ Oldingi','callback_data':f'bulk:page:{node}:{page-1}'})
    if page+1<count:nav.append({'text':'Keyingi ▶️','callback_data':f'bulk:page:{node}:{page+1}'})
    if nav:rows.append(nav)
    rows.extend([[{'text':'⬅️ Orqaga','callback_data':'section:'+section['parent']},{'text':'🏠 Asosiy menyu','callback_data':'home'}]])
    return text,{'inline_keyboard':rows}
def contract_view(node,ident):
    section=SECTIONS[node];docs=section['documents'];document=next((d for d in docs if d['id']==ident),None)
    if document is None:raise ValueError('Hujjat topilmadi')
    rows=[];text=document['title']+'\n\nMatn saytdagi namunadan olinadi.'
    if document.get('unavailable'):text+='\n'+document['unavailable']
    else:
        spec=TemplateSpec(ident)
        if spec.ready:rows.append([{'text':'📝 Hujjatni to‘ldirish','callback_data':'doc:start:'+ident}])
        else:text+='\nTanlovli shartlari alohida moslashtirishni talab qiladi; namuna yuklangan.'
        if spec.unused_fields:text+='\nManba formasidagi ayrim savollar preview matniga ulanmagan va so‘ralmaydi.'
        if spec.source_adjustments:text+='\n'+'\n'.join(spec.source_adjustments)
        if ident=='2084':text+='\nManba sarlavhasidagi qo‘shimcha notarius F.I.O. va davlat idorasi raqami uchun bo‘sh joy Wordda qo‘lda to‘ldiriladi.'
    rows.extend([[{'text':'⬅️ Ro‘yxat','callback_data':f"bulk:page:{node}:{docs.index(document)//PAGE_SIZE}"}],[{'text':'🏠 Asosiy menyu','callback_data':'home'}]])
    return text,{'inline_keyboard':rows}
