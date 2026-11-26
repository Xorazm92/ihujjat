import io
import sqlite3
import unittest
import zipfile
from pathlib import Path
from docx import Document
from custom_templates import analyze,CustomSpec,CustomStore,MAX_FILE
from accounts import AccountStore
from bot import NODES
from test_bot import FakeBot
from test_profile import COMPANY

def make_template():
    d=Document();p=d.add_paragraph('Boshlanish ');p.add_run('{{Sotuvchi korxo').bold=True;p.add_run('naning nomi}} va {{Xaridor korxonaning nomi}} yakun')
    d.add_paragraph('Takror {{Sotuvchi korxonaning nomi}}')
    d.add_table(rows=1,cols=1).cell(0,0).text='STIR {{Sotuvchining STIR raqami}}'
    d.sections[0].header.paragraphs[0].text='{{Xaridor korxonaning nomi}}'
    d.sections[0].footer.paragraphs[0].text='Telefon {{Sotuvchining telefon raqami?}}'
    buf=io.BytesIO();d.save(buf);return buf.getvalue()

def send_upload(bot,actor,data,name='template.docx'):
    bot.download_docx=lambda document:data
    bot.handle({'message':{'from':{'id':actor},'chat':{'id':actor,'type':'private'},'document':{'file_id':'TEST','file_name':name,'file_size':len(data)}}})

class UploadTests(unittest.TestCase):
    def test_split_runs_repeated_markers_headers_tables_and_style_fidelity(self):
        source=make_template();fields,body=analyze(source);self.assertEqual(len(fields),4)
        spec=CustomSpec(dict(id='9000000000000001',title='Custom',fields=fields,docx=source))
        output=spec.make_docx({'1':'TEST MCHJ','2':'OTHER MCHJ','3':'123456789','4':'-'})
        original=zipfile.ZipFile(io.BytesIO(source));result=zipfile.ZipFile(io.BytesIO(output))
        self.assertEqual(original.read('word/styles.xml'),result.read('word/styles.xml'))
        document=Document(io.BytesIO(output));self.assertEqual(document.paragraphs[0].text,'Boshlanish TEST MCHJ va OTHER MCHJ yakun')
        self.assertTrue(document.paragraphs[0].runs[1].bold)
        self.assertEqual(document.paragraphs[1].text,'Takror TEST MCHJ')
        self.assertEqual(document.tables[0].cell(0,0).text,'STIR 123456789')
        self.assertEqual(document.sections[0].header.paragraphs[0].text,'OTHER MCHJ')
        self.assertEqual(document.sections[0].footer.paragraphs[0].text,'Telefon ')
        with self.assertRaises(ValueError):spec.make_docx({'1':'TEST','2':'OTHER','3':'123'})

    def test_file_and_placeholder_validation(self):
        for data in [b'not docx',b'x'*(MAX_FILE+1)]:
            with self.assertRaises(ValueError):analyze(data)
        for text in ['No markers','Bad {{}}','Bad {{Name','{{name}} {{name?}}']:
            d=Document();d.add_paragraph(text);buf=io.BytesIO();d.save(buf)
            with self.assertRaises(ValueError):analyze(buf.getvalue())
        source=make_template();buf=io.BytesIO()
        with zipfile.ZipFile(buf,'w') as out:
            with zipfile.ZipFile(io.BytesIO(source)) as original:
                for name in original.namelist():out.writestr(name,original.read(name))
            out.writestr('word/vbaProject.bin',b'bad')
        with self.assertRaises(ValueError):analyze(buf.getvalue())

    def test_permission_store_reload_and_category_validation(self):
        db=sqlite3.connect(':memory:');access=AccountStore(db);access.set_owner(1);store=CustomStore(db)
        with self.assertRaises(PermissionError):store.publish(2,access,'contracts.1','Unauthorized',make_template(),NODES)
        with self.assertRaises(ValueError):store.publish(1,access,'contracts','Invalid category',make_template(),NODES)
        ident=store.publish(1,access,'contracts.1','New template',make_template(),NODES)
        self.assertEqual(CustomStore(db).spec(ident).title,'New template');self.assertEqual(len(store.list()),1);db.close()

    def test_upload_publish_search_and_document_fill_without_restart(self):
        b=FakeBot();b.accounts.set_owner(1);b.callback('search',chat=3);b.message('ijara',chat=3)
        b.callback('admin:template_add');b.message('Noyob sotuv shabloni');s=b.upload.sessions[1]
        b.callback(b.upload.action(s,'node','contracts.1'));send_upload(b,1,make_template())
        self.assertEqual(s['mode'],'review');self.assertFalse(b.customs.list());old=b.upload.action(s,'publish')
        b.callback(old);ident=b.customs.list()[0]['id'];self.assertEqual(len(b.search.index.documents),671);self.assertIn(3,b.search.sessions)
        b.callback(old);self.assertEqual(len(b.customs.list()),1)
        b.callback('section:contracts.1');self.assertIn('Jami 16',b.calls[-1][1]['text'])
        b.callback('cat:contracts.1:page:1');self.assertIn('Noyob',b.calls[-1][1]['text'])
        b.callback('search',chat=2);b.message('Noyob sotuv',chat=2);session=b.search.sessions[2]
        self.assertEqual(session['results'][0][0]['id'],ident);b.callback(f"srch:{session['key']}:doc:0",chat=2)
        b.callback('doc:start:'+ident,chat=2);flow=b.legal.active[2];draft=flow.sessions[2]
        for value in ['Seller','Buyer','123456789','-']:b.message(value,chat=2)
        self.assertEqual(draft['mode'],'review');self.assertFalse(b.documents)
        b.callback(flow.action(draft,'generate'),chat=2);self.assertEqual(len(b.documents),1)
        self.assertIn('Seller',Document(io.BytesIO(b.documents[0][1])).paragraphs[0].text)

    def test_firm_autofill_for_custom_template(self):
        b=FakeBot();b.accounts.set_owner(1);ident=b.customs.publish(1,b.accounts,'contracts.1','Firm template',make_template(),NODES);b.refresh_custom_search()
        firm=b.companies.save(2,COMPANY);b.callback('doc:start:'+ident,chat=2);flow=b.legal.active[2];s=flow.sessions[2]
        b.callback(flow.action(s,'firm'+firm),chat=2);self.assertEqual(s['roles'],['seller','buyer'])
        b.callback(flow.action(s,'role0'),chat=2);self.assertEqual(s['answers']['1'],COMPANY['name']);self.assertEqual(s['answers']['3'],COMPANY['stir'])
        self.assertEqual(flow.fields[s['index']]['id'],'2');b.message('Buyer',chat=2);self.assertEqual(s['mode'],'review')
        b.callback(flow.action(s,'generate'),chat=2);self.assertEqual(len(b.documents),1)

    def test_revoked_admin_cancel_stale_forgery_and_large_file(self):
        b=FakeBot();b.accounts.set_owner(1);b.accounts.add_admin(1,2)
        b.callback('admin:template_add',chat=3);self.assertNotIn(3,b.upload.sessions)
        b.callback('admin:template_add',chat=1,kind='group');self.assertNotIn(1,b.upload.sessions)
        b.callback('admin:template_add',chat=2);b.message('Draft',chat=2);s=b.upload.sessions[2];b.callback(b.upload.action(s,'node','contracts.1'),chat=2)
        send_upload(b,2,b'not docx');self.assertEqual(s['mode'],'file');send_upload(b,2,make_template());self.assertEqual(s['mode'],'review')
        b.accounts.remove_admin(1,2);b.callback(b.upload.action(s,'publish'),chat=2);self.assertFalse(b.customs.list());self.assertNotIn(2,b.upload.sessions)
        b.callback('admin:template_add');b.message('Draft');b.message('/cancel');self.assertFalse(b.customs.list())
        b.callback('admin:template_add');b.message('Draft');b.callback('section:contracts.1');self.assertNotIn(1,b.upload.sessions)

    def test_example_download_and_callbacks_limits(self):
        b=FakeBot();b.accounts.set_owner(1);b.callback('admin:template_example');self.assertEqual(len(b.documents),1)
        fields,_=analyze(b.documents[0][1]);self.assertEqual(len(fields),14)
        b.callback('admin:template_add');b.message('Example');s=b.upload.sessions[1]
        for node in ['notarial','notarial.3','notarial.3.9']:
            b.callback(b.upload.action(s,'node',node))
            for row in b.calls[-1][1]['reply_markup']['inline_keyboard']:
                for button in row:self.assertLessEqual(len(button['callback_data'].encode()),64)

if __name__=='__main__':unittest.main()
