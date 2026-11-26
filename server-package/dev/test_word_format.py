import io
import unittest
from docx import Document
from word_format import align_seals
from lease import make_docx
from test_bot import sample_answers

class SealTests(unittest.TestCase):
    def test_lease_seals_share_row_and_original_text_retained(self):
        d=Document(io.BytesIO(make_docx(sample_answers())));table=d.tables[-1]
        self.assertEqual([c.text for c in table.rows[-1].cells],['Муҳр','Муҳр'])
        self.assertTrue(all('Имзо' in c.text for c in table.rows[-2].cells))
        before=d.element.xml;align_seals(d);self.assertEqual(d.element.xml,before)
    def test_multiline_long_fields_and_style_retained(self):
        d=Document();t=d.add_table(rows=1,cols=2)
        t.cell(0,0).paragraphs[0].add_run('Long company\nAddress\nSignature\n\n\nMuhr').bold=True
        t.cell(0,1).text='Company\nSignature\nMuhr'
        align_seals(d)
        self.assertEqual([c.text for c in t.rows[-1].cells],['Muhr','Muhr'])
        self.assertEqual(t.cell(0,0).text,'Long company\nAddress\nSignature')
        self.assertTrue(t.cell(0,0).paragraphs[0].runs[0].bold)
    def test_single_and_vertical_merge_untouched(self):
        d=Document();t=d.add_table(rows=1,cols=2);t.cell(0,0).text='Company\nMuhr';t.cell(0,1).text='No seal'
        before=d.element.xml;align_seals(d);self.assertEqual(d.element.xml,before)

if __name__=='__main__':unittest.main()
