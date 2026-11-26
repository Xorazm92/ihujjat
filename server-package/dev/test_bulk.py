import unittest
import bulk
from bot import section_view
from test_bot import FakeBot
from template_engine import TemplateSpec,sample_answers,MARKER
class BulkTests(unittest.TestCase):
    def test_notarial_branches_preserve_fields_and_exclude_other_options(self):
        import itertools
        for ident in ['254','234','216','2084','267','265','259','225','189']:
            spec=TemplateSpec(ident)
            groups=[g for g in spec.radio_groups if g['id'] not in spec.omitted_radio_questions]
            for options in itertools.product(*(g['radios'] for g in groups)):
                answers=sample_answers(spec)
                selected={g['id']:r['id'] for g,r in zip(groups,options)}
                for g,r in zip(groups,options):answers[g['id']]=r['label'].strip()
                tree=spec.filled_tree(answers)
                self.assertFalse(tree.xpath('.//*[@data-choice-sentinel]'))
                for element in tree.xpath('.//*[@data-choice-group]'):
                    self.assertEqual(element.get('data-choice-option'),selected[element.get('data-choice-group')])
                    self.assertNotIn('display: none',element.get('style',''))
                    marker=MARKER.search(element.get('class',''))
                    if marker:self.assertEqual(element.text,spec.values(answers)[marker[1]])
                self.assertTrue(spec.make_docx(answers).startswith(b'PK'))
    def test_all_sections_routes_and_flows(self):
        self.assertEqual(len(bulk.SECTIONS),41)
        for node,section in bulk.SECTIONS.items():
            self.assertEqual(section_view(node),bulk.list_view(node))
            seen=[]
            for page in range(max(1,(len(section['documents'])+bulk.PAGE_SIZE-1)//bulk.PAGE_SIZE)):
                text,k=bulk.list_view(node,page);self.assertLess(len(text),4096)
                for row in k['inline_keyboard']:
                    for b in row:
                        callback=b.get('callback_data','');self.assertLessEqual(len(callback.encode()),64)
                        if callback.startswith('bulk:doc:'):seen.append(callback.split(':')[-1])
            self.assertEqual(seen,[d['id'] for d in section['documents']])
            for d in section['documents']:
                text,k=bulk.contract_view(node,d['id']);self.assertLess(len(text),4096)
                if d.get('unavailable'):continue
                spec=TemplateSpec(d['id'])
                if not spec.ready:
                    self.assertFalse(any(b.get('callback_data','').startswith('doc:start:') for row in k['inline_keyboard'] for b in row));continue
                bot=FakeBot();bot.callback(f"bulk:doc:{node}:{d['id']}");self.assertEqual(bot.calls[-1][0],'editMessageText')
                bot.callback('doc:start:'+d['id']);flow=bot.legal.active[1];session=flow.sessions[1]
                answers=sample_answers(spec)
                for field in spec.fields:
                    if field.get('choices'):bot.callback(flow.action(session,'pick0'))
                    else:bot.message(answers[field['id']])
                self.assertEqual(session['mode'],'review',d['id']);self.assertFalse(bot.documents)
                bot.callback(flow.action(session,'generate'));self.assertTrue(bot.documents,d['id'])
    def test_exchange_vehicle_fields_are_independent(self):
        spec=TemplateSpec('189');answers=sample_answers(spec)
        answers['36']='BIRINCHI_AVTO';answers['49']='IKKINCHI_AVTO'
        text=spec.filled_tree(answers).text_content()
        self.assertIn('BIRINCHI_AVTO',text);self.assertIn('IKKINCHI_AVTO',text)
        self.assertNotIn('49',spec.aliases)
    def test_radio_variants_exclusive(self):
        for ident in ['2335','2336','33','39']:
            spec=TemplateSpec(ident)
            for field in spec.fields:
                if not field.get('choices'):continue
                for choice in field['choices']:
                    answers=sample_answers(spec);answers[field['id']]=choice
                    tree=spec.filled_tree(answers)
                    node=next(e for e in tree.iter() if e.get('class')=='structures structure-'+field['id'])
                    self.assertEqual(node.text,field['choice_output'][choice])
