import json,re,unittest
from pathlib import Path
from bot import search_index,section_view,NODES
from display_names import NAMES,PAGE_SIZE,display_title,latin
from template_engine import TemplateSpec

class DisplayNamesTests(unittest.TestCase):
    def test_all_names_are_latin_unique_and_preserve_template_titles(self):
        docs=search_index().documents
        self.assertEqual(set(docs),set(NAMES))
        self.assertEqual(len(set(n.casefold() for n in NAMES.values())),len(NAMES))
        for ident,name in NAMES.items():
            self.assertFalse(re.search('[А-Яа-яЁёЎўҚқҒғҲҳ]',name),ident)
            self.assertNotIn('…',name)
            source=Path(__file__).parent/'templates'/('legal_'+ident+'.json')
            if source.exists():self.assertEqual(TemplateSpec(ident).title,json.loads(source.read_text(encoding='utf8'))['title'])
        self.assertEqual(latin('Жисмоний шахс ижараси'),'Jismoniy shaxs ijarasi')
        self.assertTrue(any(v=='Garovdagi transportni kompleks sug‘urtalash' for v in NAMES.values()))

    def test_every_catalog_page_has_ten_and_safe_buttons(self):
        self.assertEqual(PAGE_SIZE,10)
        docs=search_index().documents
        for node,value in NODES.items():
            ids=[d['id'] for d in docs.values() if any(l['node']==node for l in d['locations'])]
            if not ids:continue
            seen=[]
            for page in range((len(ids)+9)//10):
                location=next(l for d in docs.values() for l in d['locations'] if l['node']==node)
                # Route through the actual next-page callback from the section's view.
                from test_bot import FakeBot
                bot=FakeBot();bot.callback('section:'+node)
                if page:
                    for _ in range(page):
                        keyboard=bot.calls[-1][1]['reply_markup']
                        nxt=next(b['callback_data'] for row in keyboard['inline_keyboard'] for b in row if b['text']=='Keyingi ▶️')
                        bot.callback(nxt)
                payload=bot.calls[-1][1];self.assertLess(len(payload['text']),4096)
                buttons=[b for row in payload['reply_markup']['inline_keyboard'] for b in row if b['text'].isdigit()]
                self.assertEqual(len(buttons),min(10,len(ids)-page*10),node)
                self.assertTrue(all(len(row)<=5 for row in payload['reply_markup']['inline_keyboard']))
                seen.extend(int(b['text']) for b in buttons)
            self.assertEqual(seen,list(range(1,len(ids)+1)))
