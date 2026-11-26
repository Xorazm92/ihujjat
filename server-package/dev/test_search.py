"""Search quality and Telegram routing checks, without network calls."""
import json
import time
import unittest
from pathlib import Path
from bot import search_index
from search import normalize, tokens, SearchIndex
from test_bot import FakeBot

class SearchTests(unittest.TestCase):
    def setUp(self):
        self.index=search_index()

    def test_complete_catalog_and_unique_results(self):
        ids={d['id'] for d in json.loads((Path(__file__).parent/'all_catalog.json').read_text(encoding='utf8'))['documents']}
        self.assertEqual(set(self.index.documents),ids)
        self.assertEqual(len(ids),670)
        results=self.index.find('shartnoma')
        self.assertEqual(len(results),len({d['id'] for d,_,_ in results}))
        for document in self.index.documents.values():
            for location in document['locations']:
                text,k=location['view'](document['id'],location['number'])
                self.assertLess(len(text),4096)
                self.assertTrue(k['inline_keyboard'])

    def test_scripts_apostrophes_and_case(self):
        for a,b in [('IJARA','ижара'),('ko‘chmas mulk','кўчмас мулк'),("ko'chmas mulk",'kochmas mulk'),('gʻisht','ғишт')]:
            self.assertEqual(normalize(a),normalize(b))
            self.assertEqual([d['id'] for d,_,_ in self.index.find(a)],
                             [d['id'] for d,_,_ in self.index.find(b)])
        self.assertEqual(tokens('mashina'),tokens('автомобил'))

    def test_relevance_synonyms_typos_and_id(self):
        self.assertEqual(self.index.find('mehnat shartnomasi')[0][0]['id'],'120')
        self.assertIn('2548',[d['id'] for d,_,_ in self.index.find('mashina ijara')])
        self.assertTrue(self.index.find('alment'))
        self.assertTrue(all(label=='Yaqin moslik' for _,_,label in self.index.find('alment')))
        self.assertEqual(self.index.find('2703')[0][0]['id'],'2703')
        self.assertFalse(self.index.find('999999999999'))
        self.assertFalse(self.index.find('zzzfoooquux'))
        self.assertFalse(self.index.find('va oid'))
        fixture=SearchIndex.__new__(SearchIndex)
        fixture.documents={'1':{'id':'1','title':'Oddiy hujjat','title_words':{'oddiy','hujjat'},
            'body_words':{'depozit','mablag'},'locations':[{'words':{'arizalar'}}]}}
        self.assertEqual(fixture.find('depozit mablag')[0][2],'Matndan topildi')
        self.assertFalse(fixture.find('depozit'))

    def test_search_paging_open_return_and_start_document(self):
        bot=FakeBot();bot.callback('search');bot.message('ijara')
        session=bot.search.sessions[1];key=session['key']
        bot.callback(f'srch:{key}:page:1')
        self.assertIn('Sahifa 2/',bot.calls[-1][1]['text'])
        bot.callback(f'srch:{key}:doc:0')
        keyboard=bot.calls[-1][1]['reply_markup']['inline_keyboard']
        back=keyboard[0][0]['callback_data'];bot.callback(back)
        self.assertIn('Sahifa 1/',bot.calls[-1][1]['text'])
        bot.message('2703');session=bot.search.sessions[1]
        bot.callback(f"srch:{session['key']}:doc:0")
        start=next(b['callback_data'] for row in bot.calls[-1][1]['reply_markup']['inline_keyboard'] for b in row if b.get('callback_data','').endswith(':start'))
        bot.callback(start)
        self.assertIn(1,bot.lease.sessions);self.assertNotIn(1,bot.search.sessions)

    def test_isolation_stale_expiry_cancel_and_validation(self):
        bot=FakeBot();bot.callback('search');bot.message('ijara');old=bot.search.sessions[1]['key']
        bot.callback('search',chat=2);bot.message('aliment',chat=2)
        self.assertNotEqual(bot.search.sessions[1]['query'],bot.search.sessions[2]['query'])
        bot.message('aliment');bot.callback(f'srch:{old}:doc:0')
        self.assertIn('eskirgan',bot.calls[-1][1]['text'])
        bot.message('a'*121);self.assertIn('2–120',bot.calls[-1][1]['text'])
        bot.message('😀');self.assertIn('2–120',bot.calls[-1][1]['text'])
        bot.message('ijara\nuy');self.assertIn('bitta qatorda',bot.calls[-1][1]['text'])
        bot.message('/cancel');self.assertNotIn(1,bot.search.sessions)
        bot.message('/search');self.assertIn(1,bot.search.sessions)
        key=bot.search.sessions[1]['key'];bot.search.sessions[1]['expires']=time.time()-1
        bot.callback(f'srch:{key}:page:0');self.assertIn('eskirgan',bot.calls[-1][1]['text'])
        bot.callback('search',chat=3,kind='group');self.assertNotIn(3,bot.search.sessions)
        bot.callback('search');bot.callback('home');self.assertNotIn(1,bot.search.sessions)
        bot.callback('search');bot.message('/start');self.assertNotIn(1,bot.search.sessions)

    def test_active_questionnaire_and_unavailable_source(self):
        bot=FakeBot();bot.callback('doc:start:120');session=bot.legal.active[1].sessions[1]
        before=dict(session['answers']);bot.callback('search')
        self.assertIn('Avval hujjatni',bot.calls[-1][1]['text'])
        self.assertEqual(session['answers'],before);self.assertNotIn(1,bot.search.sessions)
        bot.message('/cancel');bot.callback('search');bot.message('2538')
        self.assertIn('Manba ochilmayapti',bot.calls[-1][1]['text'])
        key=bot.search.sessions[1]['key'];bot.callback(f'srch:{key}:doc:0')
        self.assertFalse(any(b.get('callback_data','').startswith('doc:start:') for row in bot.calls[-1][1]['reply_markup']['inline_keyboard'] for b in row))

    def test_every_page_obeys_telegram_limits_and_bounds(self):
        bot=FakeBot();bot.callback('search');bot.message('shartnoma');s=bot.search.sessions[1]
        for page in range((len(s['results'])+9)//10):
            text,k=bot.search.results_view(s,page);self.assertLessEqual(len(text),4096)
            for row in k['inline_keyboard']:
                for b in row:self.assertLessEqual(len(b.get('callback_data','').encode()),64)
        with self.assertRaises(ValueError):bot.search.results_view(s,-1)
        bot.callback(f"srch:{s['key']}:doc:99999")
        bot.callback(f"srch:{s['key']}:page:99999")

if __name__=='__main__':unittest.main()
