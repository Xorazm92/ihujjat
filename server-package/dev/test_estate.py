"""Ko‘chmas mulk katalogi, menyusi va tanlovli ijara oqimi."""
import io
import itertools
import unittest
import zipfile
from lxml import etree
import estate
from bot import section_view
from template_engine import TemplateSpec, sample_answers
from test_bot import FakeBot


class EstateTests(unittest.TestCase):
    def test_catalog_routes_and_templates(self):
        self.assertEqual(len(estate.DOCUMENTS), 15)
        identifiers = []
        for page in range(((len(estate.DOCUMENTS)+estate.PAGE_SIZE-1)//estate.PAGE_SIZE)):
            text, keyboard = estate.list_view(page)
            self.assertLess(len(text), 4096)
            for row in keyboard['inline_keyboard']:
                for button in row:
                    callback = button['callback_data']
                    self.assertLessEqual(len(callback.encode()), 64)
                    if callback.startswith('re:contract:'):
                        identifiers.append(callback.split(':')[-1])
        self.assertEqual(identifiers, [d['id'] for d in estate.DOCUMENTS])
        self.assertEqual(section_view('contracts.1'), estate.list_view())
        for document in estate.DOCUMENTS:
            spec = TemplateSpec(document['id'])
            self.assertTrue(spec.ready)
            text, keyboard = estate.contract_view(document['id'])
            self.assertLess(len(text), 4096)
            self.assertEqual(keyboard['inline_keyboard'][0][0]['callback_data'], 'doc:start:' + document['id'])
            self.assertFalse(any('url' in b for row in keyboard['inline_keyboard'] for b in row))

    def test_root_navigation_and_generation(self):
        bot = FakeBot()
        for callback in ['section:contracts.1', 're:page:1', 're:contract:25']:
            bot.callback(callback)
            self.assertEqual(bot.calls[-1][0], 'editMessageText')
        spec = TemplateSpec('25')
        bot.callback('doc:start:25')
        flow = bot.legal.active[1]
        session = flow.sessions[1]
        for field in spec.fields:
            if field.get('choices'):
                self.assertTrue(any(button['callback_data'].endswith(':pick0')
                                    for row in bot.calls[-1][1]['reply_markup']['inline_keyboard'] for button in row))
                bot.callback(flow.action(session, 'pick0'))
            else:
                bot.message(sample_answers(spec)[field['id']])
        self.assertEqual(session['mode'], 'review')
        self.assertFalse(bot.documents)
        bot.callback(flow.action(session, 'generate'))
        self.assertTrue(bot.documents[0][2].endswith( 'Shartnoma_25.docx'))

    def test_all_eight_rental_choices(self):
        spec = TemplateSpec('25')
        self.assertEqual(spec.omitted_radio_questions, ['30'])
        self.assertNotIn('30', spec.by_id)
        fields = [spec.by_id[ident] for ident in ['27', '33', '36']]
        ns = {'w': 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
        for options in itertools.product(*[field['choices'] for field in fields]):
            answers = sample_answers(spec)
            answers.update({field['id']: selected for field, selected in zip(fields, options)})
            tree = spec.filled_tree(answers)
            xml = zipfile.ZipFile(io.BytesIO(spec.make_docx(answers))).read('word/document.xml')
            text = ''.join(etree.fromstring(xml).xpath('//w:t/text()', namespaces=ns))
            self.assertNotIn('{{', text)
            for field, selected in zip(fields, options):
                node = next(e for e in tree.iter() if e.get('class') == 'structures structure-' + field['id'])
                self.assertEqual(node.text, field['choice_output'][selected])
                self.assertIn(node.text, text)
        with self.assertRaises(ValueError):
            spec.validate('27', 'ha')


if __name__ == '__main__':
    unittest.main()
