from display_names import display_title
import unittest
from test_bot import FakeBot
from template_engine import TemplateSpec,sample_answers

class FillChoiceTests(unittest.TestCase):
    def setUp(self):
        self.b=FakeBot();self.b.billing.ensure(1)
        with self.b.companies.db:self.b.companies.db.execute("INSERT INTO access_settings VALUES ('miniapp_url','https://mini.example.test')")
    def test_choice_before_flow_and_no_main_pilot_button(self):
        self.b.callback('lease:start')
        message=self.b.calls[-1][1]
        self.assertIn('qanday to‘ldirasiz',message['text'])
        self.assertIn('template=2703',str(message['reply_markup']))
        self.assertFalse(self.b.lease.sessions)
        self.assertNotIn('web_app',str(self.b.menu(1)))
        self.b.callback('fill:bot:2703');self.assertIn(1,self.b.lease.sessions)
    def test_selected_generic_document_and_chat_flow(self):
        self.b.callback('doc:start:54');self.assertIn('template=54',str(self.b.calls[-1]))
        self.assertFalse(self.b.legal.active)
        self.b.callback('fill:bot:54');self.assertIn(1,self.b.legal.active)
        self.assertEqual(self.b.legal.active[1].template_id,'54')
    def test_selected_schema_choices_validation_and_word(self):
        opened=self.b.mini.bootstrap(1,'54');spec=TemplateSpec('54')
        self.assertEqual(opened['title'],display_title(spec.id,spec.title))
        self.assertTrue(any(f['choices'] for f in opened['fields']))
        p={'request_id':opened['request_id'],'template_id':'2703','answers':sample_answers(spec)}
        self.assertEqual(self.b.mini.context(1,p['request_id']).id,'54')
        self.assertFalse(self.b.mini.normalized(1,p)[1])
        self.b.mini.submit(1,p);self.b.mini.process()
        row=self.b.archive_store.row(self.b.archive_store.owned(1)[0]['seq'],1)
        self.assertEqual(row['template_id'],'54');self.assertEqual(row['title'],spec.title)
        self.assertEqual(self.b.billing.summary(1)['free_left'],4)
    def test_group_cannot_start_or_choose(self):
        self.b.callback('fill:bot:54',chat=1,kind='group');self.assertFalse(self.b.legal.active)
    def test_missing_template_rejected(self):
        with self.assertRaises(ValueError):self.b.mini.bootstrap(1,'999999999999999')
        self.assertFalse(self.b.mini.pending())

if __name__=='__main__':unittest.main()
