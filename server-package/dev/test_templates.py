"""Ko‘p shartnomali integratsiya va katalog tekshiruvlari; tarmoqsiz."""
import unittest
import io
import zipfile
from lxml import etree
from contracts import DOCUMENTS, PAGE_SIZE, contract_view, list_view
from template_engine import TemplateSpec, sample_answers, MARKER
from test_bot import FakeBot


class TemplateTests(unittest.TestCase):
    def test_catalog_and_routes(self):
        self.assertEqual(len(DOCUMENTS), 85)
        self.assertEqual(len({d['id'] for d in DOCUMENTS}), 85)
        selections = []
        for page in range((len(DOCUMENTS) + PAGE_SIZE - 1) // PAGE_SIZE):
            text, keyboard = list_view(page)
            self.assertLess(len(text), 4096)
            for row in keyboard['inline_keyboard']:
                for button in row:
                    data = button['callback_data']
                    self.assertLessEqual(len(data.encode()), 64)
                    if data.startswith('contract:'):
                        selections.append(int(data.split(':')[1]))
        self.assertEqual(selections, list(range(85)))
        for index, document in enumerate(DOCUMENTS):
            text, keyboard = contract_view(index)
            self.assertLess(len(text), 4096)
            urls = [b['url'] for row in keyboard['inline_keyboard'] for b in row if 'url' in b]
            self.assertEqual(urls, [])

    def test_multiple_document_flows_edit_cancel_isolation(self):
        bot = FakeBot()
        for chat_id, ident in [(1, '2698'), (2, '2696'), (3, '648')]:
            spec = TemplateSpec(ident)
            self.assertTrue(spec.ready)
            bot.callback('doc:start:' + ident, chat=chat_id)
            flow = bot.legal.active[chat_id]
            session = flow.sessions[chat_id]
            values = sample_answers(spec)
            for field in spec.fields:
                bot.message(values[field['id']], chat=chat_id)
            self.assertEqual(session['mode'], 'review')
            self.assertFalse(bot.documents)
        for chat_id in [1, 2, 3]:
            flow = bot.legal.active[chat_id]
            session = flow.sessions[chat_id]
            bot.callback(flow.action(session, 'generate'), chat=chat_id)
        self.assertEqual(len(bot.documents), 3)
        self.assertEqual({d[0] for d in bot.documents}, {1, 2, 3})
        self.assertEqual(len({d[2] for d in bot.documents}), 3)
        bot.callback('doc:start:2698')
        bot.message('/cancel')
        self.assertNotIn(1, bot.legal.active)

    def test_special_source_and_recovery(self):
        special = TemplateSpec('54')
        self.assertTrue(special.ready)
        _, keyboard = contract_view(next(i for i, d in enumerate(DOCUMENTS) if d['id'] == '54'))
        self.assertTrue(any(b.get('callback_data', '').startswith('doc:start:')
                             for row in keyboard['inline_keyboard'] for b in row))
        spec = TemplateSpec('651')
        self.assertEqual(spec.recovered_fields, ['27', '28', '30'])
        self.assertTrue(all(spec.by_id[key]['label'] for key in spec.recovered_fields))
        for selected in special.by_id['39']['choices']:
            answers = sample_answers(special)
            answers['39'] = selected
            filled = special.filled_tree(answers).text_content()
            rendered = special.by_id['39']['choice_output'][selected]
            self.assertIn(rendered, filled)
            for other in special.by_id['39']['choice_output'].values():
                if other != rendered:
                    self.assertNotIn(other, filled)
            self.assertIn('ҳамда Низом асосида', filled)
        with self.assertRaises(ValueError):
            special.validate('39', 'boshqa')

    def test_private_chat_and_exit(self):
        bot = FakeBot()
        bot.callback('doc:start:2698', kind='group')
        self.assertFalse(bot.legal.active)
        bot.callback('doc:start:2698')
        bot.message('/start')
        self.assertFalse(bot.legal.active)
        self.assertEqual(bot.calls[-1][0], 'sendMessage')
        bot.callback('doc:start:2698')
        bot.legal.active[1].sessions[1]['expires'] = 0
        bot.message('/start', chat=2)
        self.assertFalse(bot.legal.active)

    def test_word_title_and_narrative_layout(self):
        spec = TemplateSpec('1991')
        payload = spec.make_docx(sample_answers(spec))
        archive = zipfile.ZipFile(io.BytesIO(payload))
        ns = {'w': 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
        styles = etree.fromstring(archive.read('word/styles.xml'))
        self.assertFalse(styles.findall('.//w:pBdr', ns))
        document = etree.fromstring(archive.read('word/document.xml'))
        self.assertTrue(document.xpath('//w:body/w:p', namespaces=ns))
        text = ''.join(document.xpath('//w:t/text()', namespaces=ns))
        self.assertIn('КРЕДИТНИНГ ШАРТЛАРИ', text)

    def test_every_field_value_replaced_in_all_templates(self):
        import estate
        documents = DOCUMENTS + estate.DOCUMENTS
        for document in documents:
            spec = TemplateSpec(document['id'])
            answers = sample_answers(spec)
            values = spec.values(answers)
            for field in spec.fields:
                if field.get('choice_output'):
                    values[field['id']] = field['choice_output'][values[field['id']]]
            for element in spec.filled_tree(answers).iter():
                match = MARKER.search(element.get('class', ''))
                if match:
                    self.assertEqual(element.text or '', values[match[1]], (spec.id, match[1]))


if __name__ == '__main__':
    unittest.main()
