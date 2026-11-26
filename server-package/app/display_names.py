"""Presentation-only document names. Original templates and legal titles stay intact."""
import json
import re
from pathlib import Path

PAGE_SIZE=10
_LETTERS=dict(zip('абвгдеёзийклмнопрстуфхцчшщъыьэюяўқғҳ',
    ['a','b','v','g','d','e','yo','z','i','y','k','l','m','n','o','p','r','s','t','u','f','x','ts','ch','sh','shch','’','i','','e','yu','ya','o‘','q','g‘','h']))
_LETTERS['ж']='j'
def latin(value):
    value=value.strip()
    value=re.sub(r'(^|[\s(])Е',r'\1Ye',value)
    value=re.sub(r'(^|[\s(])е',r'\1ye',value)
    def letter(c):
        text=_LETTERS.get(c.lower(),c)
        return text.capitalize() if c.isupper() else text
    return ''.join(letter(c) for c in value)

_path=Path(__file__).with_name('display_titles.json')
NAMES=json.loads(_path.read_text(encoding='utf8')) if _path.exists() else {}
def display_title(ident,title):
    return NAMES.get(str(ident),latin(title))

def present_documents(documents):
    return [dict(d,original_title=d.get('original_title',d['title']),title=display_title(d['id'],d['title'])) for d in documents]

def number_rows(buttons):
    return [buttons[i:i+5] for i in range(0,len(buttons),5)]
