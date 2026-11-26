import io
import json
import tempfile
import unittest
import zipfile
from pathlib import Path
from companies import CompanyStore,FIELDS,autofill,mappings,validate
from test_bot import FakeBot,sample_answers as lease_answers
from template_engine import TemplateSpec,sample_answers
from lease import FIELDS as LEASE_FIELDS
from bot import main_menu

COMPANY=dict(name='TEST MCHJ',stir='123456789',address='Toshkent',bank_name='TEST BANK',
             account='20208000123456789012',mfo='00123',oked='12345',director='Ali Valiyev',position='Direktor',phone='+998901234567')

class ProfileTests(unittest.TestCase):
    def test_persistent_private_store_and_validation(self):
        with tempfile.TemporaryDirectory() as temp:
            path=Path(temp)/'companies.sqlite3';store=CompanyStore(path)
            ident=store.save(1,COMPANY);store.db.close();store=CompanyStore(path)
            self.assertEqual(store.get(1,ident)['stir'],'123456789')
            self.assertIsNone(store.get(2,ident));self.assertFalse(store.list(2))
            with self.assertRaises(ValueError):store.save(2,COMPANY,ident)
            store.delete(2,ident);self.assertIsNotNone(store.get(1,ident))
            changed=dict(COMPANY,name='NEW MCHJ');store.save(1,changed,ident)
            self.assertEqual(len(store.list(1)),1);self.assertEqual(store.get(1,ident)['name'],'NEW MCHJ')
            store.delete(1,ident);self.assertFalse(store.list(1));store.db.close()
        for key,value in [('stir','123'),('account','1'*19),('mfo','123456'),('oked','1234'),('name','bad\nname')]:
            with self.assertRaises(ValueError):validate(key,value)
        self.assertEqual(validate('director','-'),'')

    def test_profile_create_edit_delete_and_stale_buttons(self):
        bot=FakeBot();bot.callback('profile');bot.callback('companies');s=bot.profile.sessions[1]
        bot.callback(bot.profile.action(s,'new'))
        for key,_,_ in FIELDS:bot.message(COMPANY[key])
        self.assertEqual(s['mode'],'review');self.assertFalse(bot.companies.list(1))
        old=bot.profile.action(s,'save');bot.callback(old);ident=bot.companies.list(1)[0]['id']
        bot.callback(old);self.assertIn('eskirgan',bot.calls[-1][1]['text']);self.assertEqual(len(bot.companies.list(1)),1)
        s=bot.profile.sessions[1];bot.callback(bot.profile.action(s,'edit'));bot.callback(bot.profile.action(s,'fix'));bot.message('1');bot.message('EDIT MCHJ')
        self.assertEqual(bot.companies.get(1,ident)['name'],'TEST MCHJ')
        bot.callback(bot.profile.action(s,'save'));self.assertEqual(bot.companies.get(1,ident)['name'],'EDIT MCHJ')
        s=bot.profile.sessions[1];bot.callback(bot.profile.action(s,'delete'));self.assertIsNotNone(bot.companies.get(1,ident))
        bot.callback(bot.profile.action(s,'cancel'));s=bot.profile.sessions[1];bot.callback(bot.profile.action(s,'open'+ident));s=bot.profile.sessions[1]
        bot.callback(bot.profile.action(s,'delete'));bot.callback(bot.profile.action(s,'confirmdelete'));self.assertFalse(bot.companies.list(1))

    def test_optional_missing_values_cancel_isolation_and_pagination(self):
        bot=FakeBot();bot.callback('companies');s=bot.profile.sessions[1];bot.callback(bot.profile.action(s,'new'))
        bot.message('Test');bot.message('123');self.assertEqual(s['index'],1)
        bot.message('123456789')
        for key,_,optional in FIELDS[2:]:bot.callback(bot.profile.action(s,'skip'))
        bot.callback(bot.profile.action(s,'save'));self.assertEqual(bot.companies.list(1)[0]['director'],'')
        for i in range(6):bot.companies.save(1,dict(COMPANY,name='Firma '+str(i)))
        bot.callback('companies');s=bot.profile.sessions[1];bot.callback(bot.profile.action(s,'page1'))
        self.assertEqual(bot.profile.sessions[1]['mode'],'list')
        bot.callback('companies',chat=2);self.assertIn('Jami 0',bot.calls[-1][1]['text'])
        bot.callback('profile',chat=3,kind='group');self.assertNotIn(3,bot.profile.sessions)
        bot.callback('companies');s=bot.profile.sessions[1];bot.callback(bot.profile.action(s,'new'));bot.message('UNSAVED');bot.message('/cancel');self.assertEqual(len(bot.companies.list(1)),7)

    def test_selected_party_autofill_skips_questions_and_remains_editable(self):
        bot=FakeBot();ident=bot.companies.save(1,COMPANY);bot.callback('lease:start');s=bot.lease.sessions[1]
        self.assertEqual(s['mode'],'company');bot.callback(bot.lease.action(s,'firm'+ident));bot.callback(bot.lease.action(s,'role1'))
        self.assertEqual(s['answers']['15'],COMPANY['name']);self.assertNotIn('6',s['answers'])
        original=dict(s['answers']);bot.companies.save(1,dict(COMPANY,name='CHANGED'),ident)
        self.assertEqual(s['answers'],original)
        answers=lease_answers();asked=[]
        while s['mode']=='question':
            field=LEASE_FIELDS[s['index']];asked.append(field['id']);bot.message(answers[field['id']])
        self.assertFalse(set(asked)&s['autofilled']);self.assertEqual(len(asked),len(LEASE_FIELDS)-len(s['autofilled']))
        self.assertFalse(bot.documents);bot.callback(bot.lease.action(s,'edit'))
        number=next(i+1 for i,f in enumerate(LEASE_FIELDS) if f['id']=='15');bot.message(str(number));bot.message('EDITED IN CONTRACT')
        self.assertEqual(bot.companies.get(1,ident)['name'],'CHANGED')
        bot.callback(bot.lease.action(s,'generate'));self.assertEqual(len(bot.documents),1)
        xml=zipfile.ZipFile(io.BytesIO(bot.documents[0][1])).read('word/document.xml').decode()
        self.assertIn('EDITED IN CONTRACT',xml)

    def test_generic_source_roles_missing_company_fields_and_manual_path(self):
        bot=FakeBot();ident=bot.companies.save(1,COMPANY);bot.callback('doc:start:2698');flow=bot.legal.active[1];s=flow.sessions[1]
        bot.callback(flow.action(s,'firm'+ident));self.assertEqual(s['roles'],['executor','customer']);bot.callback(flow.action(s,'role0'))
        self.assertEqual(s['answers']['7'],COMPANY['name']);self.assertEqual(s['answers']['21'],COMPANY['mfo']);self.assertNotIn('9',s['answers'])
        values=sample_answers(TemplateSpec('2698'))
        while s['mode']=='question':
            field=flow.fields[s['index']];bot.message(values[field['id']])
        self.assertEqual(s['mode'],'review');bot.message('/cancel')
        bot.callback('doc:start:2698');flow=bot.legal.active[1];s=flow.sessions[1];bot.callback(flow.action(s,'manual'))
        self.assertEqual(s['mode'],'question');self.assertFalse(s['answers'])
        spec=TemplateSpec('120');answers=autofill(spec.fields,COMPANY,'employer',spec.validate)
        self.assertEqual(answers['7'],'TEST MCHJ, Ali Valiyev');self.assertEqual(answers['31'],COMPANY['name']);self.assertEqual(answers['32'],COMPANY['address']);self.assertNotIn('8',answers)
        partial=dict(COMPANY,director='',address='');answers=autofill(spec.fields,partial,'employer',spec.validate)
        self.assertNotIn('7',answers);self.assertNotIn('32',answers)

    def test_mapping_guards_and_no_source_links(self):
        fields=[{'id':'1','label':'Ижарачининг яшаш манзили'}, {'id':'2','label':'Ижарачининг алоқа рақами'},
                {'id':'3','label':'Нотариуснинг Ф.И.О'}, {'id':'4','label':'Ариза киритилаётган ташкилот раҳбарининг Ф.И.О'},
                {'id':'5','label':'Мол-мулк номи'}, {'id':'6','label':'Банк ҳисоб рақамида сақланаётган сумма'}]
        fields.append({'id':'7','label':'Сотиб олувчи корхона номидан ҳаракат қилувчи ходимнинг Ф.И.О.'})
        self.assertFalse(mappings(fields))
        self.assertTrue(any(b.get('callback_data')=='profile' for row in main_menu()['inline_keyboard'] for b in row))
        from bot import search_index,section_view,NODES
        for node in NODES:
            text,k=section_view(node);self.assertFalse(any('url' in b for row in k['inline_keyboard'] for b in row))
        for d in search_index().documents.values():
            for location in d['locations']:
                text,k=location['view'](d['id'],location['number'])
                self.assertFalse(any('url' in b for row in k['inline_keyboard'] for b in row))

if __name__=='__main__':unittest.main()
