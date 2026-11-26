import unittest
import auto
from bot import section_view
from test_bot import FakeBot
from template_engine import TemplateSpec, sample_answers, MARKER

class AutoTests(unittest.TestCase):
    def test_routes_and_complete_generation(self):
        self.assertEqual([d['id'] for d in auto.DOCUMENTS],['2617','2548','2512'])
        self.assertEqual(section_view('contracts.2'),auto.list_view())
        for document in auto.DOCUMENTS:
            ident=document['id']
            spec=TemplateSpec(ident)
            self.assertTrue(spec.ready,spec.issues)
            answers=sample_answers(spec)
            tree=spec.filled_tree(answers)
            for element in tree.iter():
                match=MARKER.search(element.get('class',''))
                if match:
                    key=spec.aliases.get(match[1],match[1])
                    expected='' if key in spec.optional and answers[key]=='-' else answers[key]
                    self.assertEqual(element.text,expected)
            bot=FakeBot()
            bot.callback('section:contracts.2')
            bot.callback('auto:contract:'+ident)
            self.assertEqual(bot.calls[-1][0],'editMessageText')
            bot.callback('doc:start:'+ident)
            flow=bot.legal.active[1]
            session=flow.sessions[1]
            for field in spec.fields:
                bot.message(answers[field['id']])
            self.assertEqual(session['mode'],'review')
            self.assertFalse(bot.documents)
            bot.callback(flow.action(session,'generate'))
            self.assertTrue(bot.documents[0][2].endswith('Shartnoma_'+ident+'.docx'))
        with self.assertRaises(ValueError):
            auto.list_view(1)
        with self.assertRaises(ValueError):
            auto.contract_view('25')
