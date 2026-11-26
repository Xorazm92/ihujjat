import io
import json
import sys
import zipfile
import argparse
from pathlib import Path
from lxml import etree

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from template_engine import TemplateSpec, sample_answers, normalize

parser = argparse.ArgumentParser(description='Offline Word va manba matni tekshiruvi')
parser.add_argument('--catalog', default='legal_catalog.json')
parser.add_argument('--output', default='legal_audit.json')
args = parser.parse_args()
catalog = json.loads((ROOT / args.catalog).read_text(encoding='utf8'))
results = []
ns = {'w': 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
for doc in catalog['documents']:
    if doc.get('unavailable'):
        results.append({'id':doc['id'],'title':doc['title'],'source':doc['source'],
                        'status':'source_unavailable','reason':doc['unavailable'],
                        'visual_check':'not_run','live_telegram':'not_run'})
        continue
    spec = TemplateSpec(doc['id'])
    result = {'id': spec.id, 'title': spec.title, 'source': spec.source,
              'questions': len(spec.fields), 'status': 'mapped' if spec.ready else 'requires_special_handling',
              'issues': spec.issues, 'unused_source_fields': spec.unused_fields,
              'recovered_source_fields': spec.recovered_fields, 'visual_check': 'pending', 'live_telegram': 'not_run'}
    result['source_adjustments'] = spec.source_adjustments
    result['omitted_radio_questions'] = spec.omitted_radio_questions
    if spec.ready:
        try:
            answers = sample_answers(spec)
            data = spec.make_docx(answers)
            xml = zipfile.ZipFile(io.BytesIO(data)).read('word/document.xml')
            tree = etree.fromstring(xml)
            text = ''.join(tree.xpath('//w:t/text()', namespaces=ns))
            # Every filled source text node must appear in the exported text, in source order.
            source_tree = spec.filled_tree(answers)
            expected_nodes = [normalize(t) for t in source_tree.itertext()
                              if normalize(t) and not t.lstrip().startswith('.html-preview')]
            cursor = 0
            flattened = normalize(text)
            missing = []
            for source_text in expected_nodes:
                pos = flattened.find(source_text, cursor)
                if pos < 0:
                    missing.append(source_text[:90])
                else:
                    cursor = pos + len(source_text)
            result['missing_text_nodes'] = missing
            result['docx_bytes'] = len(data)
            result['status'] = 'offline_verified' if not missing else 'text_check_failed'
        except Exception as error:
            result['status'] = 'generation_failed'
            result['error'] = str(error)
    results.append(result)
(ROOT / args.output).write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding='utf8')
from collections import Counter
print(dict(Counter(r['status'] for r in results)))
for r in results:
    if r['status'] not in ('offline_verified', 'requires_special_handling'):
        print(r['id'], r.get('error'), r.get('missing_text_nodes', [])[:3])
