import unittest
import applications_kids
from bot import section_view
from test_bot import FakeBot
from template_engine import TemplateSpec, sample_answers, MARKER

class ApplicationsKidsTests(unittest.TestCase):
    def test_pagination_and_unavailable_source(self):
        self.assertEqual(len(applications_kids.DOCUMENTS),47)
        self.assertEqual(section_view('applications.2'),applications_kids.list_view())
        found=[]
        for page in range(((len(applications_kids.DOCUMENTS)+applications_kids.PAGE_SIZE-1)//applications_kids.PAGE_SIZE)):
            text,keyboard=applications_kids.list_view(page)
            self.assertLess(len(text),4096)
            for row in keyboard['inline_keyboard']:
                for button in row:
                    callback=button['callback_data']
                    self.assertLessEqual(len(callback.encode()),64)
                    if callback.startswith('kid:contract:'):found.append(callback.split(':')[-1])
        self.assertEqual(found,[d['id'] for d in applications_kids.DOCUMENTS])
        with self.assertRaises(ValueError):applications_kids.list_view(((len(applications_kids.DOCUMENTS)+applications_kids.PAGE_SIZE-1)//applications_kids.PAGE_SIZE))

    def test_all_available_flows_and_placeholders(self):
        for document in applications_kids.DOCUMENTS:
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
            bot=FakeBot();bot.callback('kid:contract:'+ident)
            self.assertEqual(bot.calls[-1][0],'editMessageText')
            bot.callback('doc:start:'+ident)
            flow=bot.legal.active[1];session=flow.sessions[1]
            for field in spec.fields:bot.message(answers[field['id']])
            self.assertEqual(session['mode'],'review',ident)
            self.assertFalse(bot.documents)
            bot.callback(flow.action(session,'generate'))
            self.assertTrue(bot.documents[0][2].endswith(spec.data['output_prefix']+'_'+ident+'.docx'))
