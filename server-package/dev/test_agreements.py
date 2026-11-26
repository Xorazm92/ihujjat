import unittest
import agreements
from bot import section_view
from test_bot import FakeBot
from template_engine import TemplateSpec, sample_answers, MARKER

class AgreementsTests(unittest.TestCase):
    def test_pagination_and_unavailable_source(self):
        self.assertEqual(len(agreements.DOCUMENTS),6)
        self.assertEqual(section_view('contracts.5'),agreements.list_view())
        found=[]
        for page in range(((len(agreements.DOCUMENTS)+agreements.PAGE_SIZE-1)//agreements.PAGE_SIZE)):
            text,keyboard=agreements.list_view(page)
            self.assertLess(len(text),4096)
            for row in keyboard['inline_keyboard']:
                for button in row:
                    callback=button['callback_data']
                    self.assertLessEqual(len(callback.encode()),64)
                    if callback.startswith('agr:contract:'):found.append(callback.split(':')[-1])
        self.assertEqual(found,[d['id'] for d in agreements.DOCUMENTS])
        with self.assertRaises(ValueError):agreements.list_view(((len(agreements.DOCUMENTS)+agreements.PAGE_SIZE-1)//agreements.PAGE_SIZE))

    def test_all_available_flows_and_placeholders(self):
        for document in agreements.DOCUMENTS:
            if document.get('unavailable'):continue
            ident=document['id'];spec=TemplateSpec(ident)
            self.assertTrue(spec.ready,spec.issues)
            answers=sample_answers(spec)
            for element in spec.filled_tree(answers).iter():
                match=MARKER.search(element.get('class',''))
                if match:
                    key=spec.aliases.get(match[1],match[1])
                    expected='' if key in spec.optional and answers[key]=='-' else answers[key]
                    self.assertEqual(element.text,expected,ident)
            bot=FakeBot();bot.callback('agr:contract:'+ident)
            self.assertEqual(bot.calls[-1][0],'editMessageText')
            bot.callback('doc:start:'+ident)
            flow=bot.legal.active[1];session=flow.sessions[1]
            for field in spec.fields:bot.message(answers[field['id']])
            self.assertEqual(session['mode'],'review',ident)
            self.assertFalse(bot.documents)
            bot.callback(flow.action(session,'generate'))
            self.assertTrue(bot.documents[0][2].endswith('Shartnoma_'+ident+'.docx'))
