"""Manbadan saqlangan JSON shablonlar uchun umumiy generator.

Matn o‘zgartirilmaydi; faqat structures structure-N maydonlari almashtiriladi.
Murakkab tanlovlar aniqlansa, shablon avtomatik yoqilmaydi.
"""
import io
import json
import re
from datetime import datetime
from pathlib import Path

from lxml import html

ROOT = Path(__file__).parent
MARKER = re.compile(r"\bstructure-(\d+)\b")


def normalize(text):
    return " ".join(text.split())


class TemplateSpec:
    def __init__(self, document_id):
        self.id = str(document_id)
        if not re.fullmatch(r"[0-9]+", self.id):
            raise ValueError("Hujjat identifikatori noto‘g‘ri")
        self.data = json.loads((ROOT / "templates" / ("legal_" + self.id + ".json")).read_text(encoding="utf8"))
        self.title, self.source = self.data["title"], self.data["source"]
        if self.source != "https://yurxizmat.uz/uz/document/" + self.id:
            raise ValueError("Manba identifikatori mos emas")
        self.radio_groups = [g for g in self.data.get("form_groups", []) if g.get("radios")]
        self.generic_radio_supported = bool(self.data.get('generic_radio_supported'))
        self.conditional_radio_supported = bool(self.data.get('conditional_radio_supported'))
        self.special_supported = self.id == "54" and {g['id'] for g in self.radio_groups} == {'17', '39'}
        self.estate_radio_supported = self.id == '25' and {g['id'] for g in self.radio_groups} == {'27', '30', '33', '36'}
        self.omitted_radio_questions = ['30'] if self.estate_radio_supported else []
        self.omitted_radio_questions += self.data.get('omitted_radio_questions', [])
        self.source_adjustments = list(self.data.get('source_adjustments', []))
        if self.special_supported:
            self.source_adjustments = [
                "Saytdagi 17-savolga mos, kirishdagi bo‘sh asoslantiruvchi hujjat joyiga tanlangan Nizom/Ustav qo‘yiladi",
                "39-savolning faqat tanlangan to‘lov shakli matnga qo‘yiladi; qolgan variantlar chiqarilmaydi",
            ]
        if self.estate_radio_supported:
            self.source_adjustments = [
                '27, 33 va 36-savollarda faqat tanlangan variant chiqariladi',
                'Manba formasidagi 30-savol matnga ulanmagan, tegishli 2.4-band previewda yo‘q; yangi band taxmin bilan qo‘shilmaydi',
            ]
        tree = self.tree()
        markers = {}
        for element in tree.iter():
            match = MARKER.search(element.get("class", ""))
            if match:
                value = normalize(element.text_content())
                if value or match[1] not in markers:
                    markers[match[1]] = value
        self.issues = []
        radios = [g for g in self.radio_groups if g['id'] not in self.omitted_radio_questions]
        if radios and not (self.special_supported or self.estate_radio_supported or self.generic_radio_supported or self.conditional_radio_supported):
            self.issues.append("Tanlovli shartlar alohida moslashtirishni talab qiladi")
        if tree.xpath('.//img | .//iframe | .//object'):
            self.issues.append("Matndan tashqari manba obyektlari bor")
        source_fields = {f["id"]: dict(f) for f in self.data["fields"]}
        if self.special_supported or self.estate_radio_supported or self.generic_radio_supported or self.conditional_radio_supported:
            for group in radios:
                source_fields[group['id']] = {'id': group['id'], 'label': group['label'],
                    'hint': 'Variantni aynan yozing: ' + ' / '.join(r['label'].strip() for r in group['radios']),
                    'choices': [r['label'].strip() for r in group['radios']]}
                if not self.conditional_radio_supported and not (self.special_supported and group['id'] == '17'):
                    original_root = html.fragment_fromstring(self.data['html'], create_parent='div')
                    original_options = {m[1]: normalize(e.text_content()) for e in original_root.iter()
                                        if (m := MARKER.search(e.get('class', ''))) and m[1] in {r['id'] for r in group['radios']} and normalize(e.text_content())}
                    source_fields[group['id']]['choice_output'] = {r['label'].strip(): original_options[r['id']] for r in group['radios']}
        self.unused_fields = sorted(set(source_fields) - set(markers), key=int)
        self.recovered_fields = sorted(set(markers) - set(source_fields), key=int)
        if radios:
            option_ids = {r["id"] for g in radios for r in g["radios"]}
            self.recovered_fields = [ident for ident in self.recovered_fields if ident not in option_ids]
        self.fields = []
        self.aliases = {}
        labels = {}
        self.optional = set()
        for ident in sorted(markers, key=int):
            if radios and ident in {r["id"] for g in radios for r in g["radios"]}:
                continue
            field = source_fields.get(ident, {"id": ident, "label": markers[ident], "hint": "", "recovered": True})
            label = normalize(field["label"])
            if not label or not markers[ident]:
                self.issues.append("Maydon tavsifi yo‘q: " + ident)
            if label in labels and not field.get('choices') and ident not in self.data.get('distinct_fields', []):
                self.aliases[ident] = labels[label]
                continue
            labels[label] = ident
            field["prompt"] = label
            # Only explicit extra rights/obligations can be omitted automatically.
            if re.search(r"бошқа (ҳуқуқ|мажбурият)|қўшимча (ҳуқуқ|мажбурият)", label.lower()):
                self.optional.add(ident)
            self.fields.append(field)
        self.by_id = {f["id"]: f for f in self.fields}
        if not self.fields or not self.data["full_text"].strip():
            self.issues.append("Matn yoki savollar bo‘sh")
        self.ready = not self.issues

    def tree(self):
        root = html.fragment_fromstring(self.data["html"], create_parent="div")
        if getattr(self, 'conditional_radio_supported', False):
            # Keep each source branch intact, including nested variable markers.
            # A synthetic question marker is removed before document rendering.
            for group in self.radio_groups:
                if group['id'] in self.omitted_radio_questions:
                    continue
                ids = {r['id'] for r in group['radios']}
                found = set()
                for element in list(root.iter()):
                    matches = MARKER.findall(element.get('class', ''))
                    option = next((ident for ident in matches if ident in ids), None)
                    if option is None:
                        continue
                    found.add(option)
                    element.set('data-choice-group', group['id'])
                    element.set('data-choice-option', option)
                    remaining = [ident for ident in matches if ident not in ids]
                    element.set('class', ' '.join('structure-' + ident for ident in remaining))
                missing = ids - found
                if missing - set(self.data.get('empty_radio_options', [])):
                    raise ValueError('Manbada tanlov shoxi topilmadi')
                sentinel = html.Element('span', {'class': 'structures structure-' + group['id'], 'data-choice-sentinel': '1'})
                sentinel.text = group['label']
                root.append(sentinel)
        if getattr(self, 'special_supported', False):
            # Source UI contains this question, but its value is absent from raw preview.
            candidates = [e for e in root.iter('span') if 'ҳамда асосида фаолият' in (e.text or '')]
            if len(candidates) != 1:
                raise ValueError('17-savol uchun manba joyi o‘zgargan')
            element = candidates[0]
            before, after = element.text.split('ҳамда асосида фаолият', 1)
            old_tail = element.tail
            element.text = before + 'ҳамда '
            option = html.Element('span', {'class': 'structures structure-17'})
            option.text = 'Ижарага олувчи фаолиятини асослантирувчи ҳужжат тури'
            option.tail = ' асосида фаолият' + after + (old_tail or '')
            element.tail = None
            element.addnext(option)
            choices = {m[1]: e for e in root.iter() if (m := MARKER.search(e.get('class', ''))) and m[1] in {'40', '41', '42'}}
            if set(choices) != {'40', '41', '42'}:
                raise ValueError('39-savol uchun manba variantlari o‘zgargan')
            choices['40'].set('class', 'structures structure-39')
            choices['40'].text = 'Ижара ҳақини тўлаш шакли'
            choices['40'].attrib.pop('style', None)
            choices['41'].drop_tree()
            choices['42'].drop_tree()
        if getattr(self, 'estate_radio_supported', False) or getattr(self, 'generic_radio_supported', False):
            for group in self.radio_groups:
                if group['id'] in self.omitted_radio_questions:
                    continue
                ids = [r['id'] for r in group['radios']]
                option_nodes = [e for e in root.iter() if (m := MARKER.search(e.get('class', ''))) and m[1] in ids]
                options = {m[1]: e for e in option_nodes if (m := MARKER.search(e.get('class', ''))) and normalize(e.text_content())}
                if set(options) != set(ids):
                    raise ValueError('Manbadagi ijara variantlari o‘zgargan')
                first = options[ids[0]]
                first.set('class', 'structures structure-' + group['id'])
                first.text = group['label']
                first.attrib.pop('style', None)
                for option in option_nodes:
                    if option is not first:
                        option.drop_tree()
        return root

    def validate(self, ident, value):
        field = self.by_id[ident]
        label = field["label"].lower()
        value = value.strip()
        if ident in self.optional and value == "-":
            return ""
        if not value or len(value) > 500 or any(ord(c) < 32 for c in value):
            raise ValueError("1–500 belgidan iborat javobni bitta qatorda yozing.")
        if field.get('choices'):
            options = {option.casefold(): option for option in field['choices']}
            if value.casefold() not in options:
                raise ValueError('Quyidagilardan birini yozing: ' + ' / '.join(field['choices']))
            return options[value.casefold()]
        digits = None
        if "стир" in label:
            digits = 9
        elif "мфо" in label:
            digits = 5
        elif "окед" in label:
            digits = 5
        elif re.search(r"ҳисоб\s*рақам|ҳисоб-рақам", label) and "банк номи" not in label and "жойлашган" not in label:
            digits = 20
        if digits:
            clean = value.replace(" ", "")
            if not re.fullmatch(r"[0-9]{%d}" % digits, clean):
                raise ValueError(f"{digits} ta raqam kiriting.")
            return clean
        if label in {"шартнома тузилган сана", "шартнома тузилган вақт", "шартномани тузиш санаси"}:
            if not re.fullmatch(r"[0-9]{2}\.[0-9]{2}\.[0-9]{4}", value):
                raise ValueError("Sanani KK.OO.YYYY shaklida yozing.")
            try:
                datetime.strptime(value, "%d.%m.%Y")
            except ValueError:
                raise ValueError("Bunday sana mavjud emas.") from None
        return value

    def values(self, answers):
        if not self.ready:
            raise ValueError("Shablonning maxsus shartlari hali moslashtirilmagan")
        values = {}
        for field in self.fields:
            ident = field["id"]
            values[ident] = self.validate(ident, answers.get(ident, "") or ("-" if ident in self.optional else ""))
        values.update({target: values[origin] for target, origin in self.aliases.items()})
        return values

    def filled_tree(self, answers):
        values = self.values(answers)
        for field in self.fields:
            if field.get('choice_output'):
                values[field['id']] = field['choice_output'][values[field['id']]]
        tree = self.tree()
        if self.conditional_radio_supported:
            selected = {g['id']: next(r['id'] for r in g['radios'] if r['label'].strip() == values[g['id']])
                        for g in self.radio_groups if g['id'] not in self.omitted_radio_questions}
            for element in list(tree.iter()):
                if element.get('data-choice-sentinel'):
                    element.drop_tree()
                elif element.get('data-choice-group'):
                    if selected[element.get('data-choice-group')] != element.get('data-choice-option'):
                        element.drop_tree()
                    else:
                        element.set('style', re.sub(r'display\s*:\s*none\s*;?', '', element.get('style', ''), flags=re.I))
        for element in list(tree.iter()):
            match = MARKER.search(element.get("class", ""))
            if match:
                value = values[match[1]]
                for child in list(element):
                    element.remove(child)
                element.text = value
        # Keep adjacent filled values and surrounding words readable without
        # changing the value stored in the field itself.
        for element in list(tree.iter()):
            if not MARKER.search(element.get('class', '')) or not element.text:
                continue
            previous, following = element.getprevious(), element.getnext()
            if previous is not None:
                before = previous.tail if previous.tail is not None else previous.text_content()
                if before and before[-1].isalnum() and element.text[0].isalnum():
                    previous.tail = (previous.tail or '') + ' '
            if following is not None and not element.tail:
                after = following.text or ''
                if after and element.text[-1].isalnum() and after[0].isalnum():
                    element.tail = ' '
        return tree

    def make_docx(self, answers):
        from word_format import clean_styles
        from copy import deepcopy
        from docx import Document
        from docx.shared import Cm, Pt, RGBColor
        from docx.enum.text import WD_ALIGN_PARAGRAPH
        from docx.enum.section import WD_ORIENT, WD_SECTION_START
        from docx.oxml import OxmlElement
        from docx.oxml.ns import qn

        tree = self.filled_tree(answers)
        document = Document()
        document.core_properties.author = ""
        document.core_properties.title = self.title
        section = document.sections[0]
        section.page_width, section.page_height = Cm(21), Cm(29.7)
        section.top_margin = section.bottom_margin = Cm(2)
        section.left_margin, section.right_margin = Cm(2.5), Cm(2)
        for name in ("Normal", "Title", "Heading 1", "Heading 2"):
            style = document.styles[name]
            style.font.name, style.font.size = "Times New Roman", Pt(self.data.get('body_font_size', 12))
            style.font.color.rgb = RGBColor(0, 0, 0)
        clean_styles(document)
        normal = document.styles["Normal"].paragraph_format
        normal.space_after, normal.line_spacing = Pt(4), 1.05
        first_paragraph = [True]
        wide_layout = [False]

        def inline(paragraph, element, bold=False, italic=False):
            if isinstance(element.tag, str) and element.tag.lower() in {"style", "script"}:
                return
            style = element.get("style", "").lower()
            bold = bold or element.tag in {"b", "strong"} or "font-weight: bold" in style
            italic = italic or element.tag in {"i", "em"} or "font-style: italic" in style
            if element.tag == "br":
                paragraph.add_run().add_break()
                return
            if self.data.get('source_tabs_as_breaks') and 'tab' in element.get('class', '').split():
                if paragraph.runs and not paragraph.runs[-1].text.endswith('\n'):
                    paragraph.add_run().add_break()
                return
            if element.text:
                run = paragraph.add_run(element.text)
                run.bold, run.italic = bold, italic
            for child in element:
                inline(paragraph, child, bold, italic)
                if child.tail:
                    run = paragraph.add_run(child.tail)
                    run.bold, run.italic = bold, italic

        def paragraph(container, element):
            if not normalize(element.text_content()):
                return
            p = container.add_paragraph()
            style = element.get("style", "").lower()
            p.alignment = (WD_ALIGN_PARAGRAPH.CENTER if "text-align: center" in style else
                           WD_ALIGN_PARAGRAPH.JUSTIFY if container is document else WD_ALIGN_PARAGRAPH.LEFT)
            p.paragraph_format.widow_control = True
            if container is document and first_paragraph[0]:
                p.style = document.styles["Title"]
                first_paragraph[0] = False
            inline(p, element)
            if container is not document:
                for run in p.runs:
                    run.font.size = Pt(9.5 if wide_layout[0] else 11)
            if len(normalize(p.text)) < 180 and p.runs and all(r.bold or not r.text.strip() for r in p.runs):
                p.paragraph_format.keep_with_next = True

        def render_table(container, element):
            source_rows = [r for r in element.iter("tr") if next((a for a in r.iterancestors() if a.tag == "table"), None) is element]
            while source_rows and not any(normalize(c.text_content()) for c in source_rows[-1] if c.tag in {'td', 'th'}):
                source_rows.pop()
            if not source_rows:
                return
            if not any(normalize(cell.text_content()) for row in source_rows for cell in row if cell.tag in {'td', 'th'}):
                return
            # Many source contracts wrap full-width narrative paragraphs in a layout
            # table. Unwrap those rows so Word can paginate the paragraphs naturally.
            layout_columns = max(sum(int(c.get('colspan', '1')) for c in row if c.tag in {'td', 'th'}) for row in source_rows)
            def full_width(cells):
                return len(cells) == 1 and int(cells[0].get('rowspan', '1')) == 1 and int(cells[0].get('colspan', '1')) == layout_columns
            if any(full_width([c for c in row if c.tag in {'td', 'th'}]) for row in source_rows):
                pending = []
                def flush():
                    if not pending:
                        return
                    subtable = html.Element('table', dict(element.attrib))
                    for row in pending:
                        subtable.append(deepcopy(row))
                    pending.clear()
                    render_table(container, subtable)
                for row in source_rows:
                    cells = [c for c in row if c.tag in {'td', 'th'}]
                    if full_width(cells):
                        flush()
                        cell = cells[0]
                        if cell.text and cell.text.strip():
                            container.add_paragraph(cell.text)
                        for child in cell:
                            walk(container, child)
                            if child.tail and child.tail.strip():
                                container.add_paragraph(child.tail)
                    else:
                        pending.append(row)
                flush()
                return
            spans = {}
            placements = []
            columns = 0
            for row_index, row in enumerate(source_rows):
                col = 0
                placement = []
                for cell in row:
                    if cell.tag not in {"td", "th"}:
                        continue
                    while spans.get((row_index, col)):
                        col += 1
                    width, height = int(cell.get("colspan", "1")), int(cell.get("rowspan", "1"))
                    placement.append((cell, col, width, height))
                    for r in range(row_index, row_index + height):
                        for c in range(col, col + width):
                            spans[(r, c)] = True
                    col += width
                columns = max(columns, col)
                placements.append(placement)
            columns = max(columns, max((c + 1 for r, c in spans), default=1))
            if columns >= 9 and container is document and not wide_layout[0]:
                landscape = document.add_section(WD_SECTION_START.NEW_PAGE)
                landscape.orientation = WD_ORIENT.LANDSCAPE
                landscape.page_width, landscape.page_height = Cm(29.7), Cm(21)
                landscape.left_margin = landscape.right_margin = Cm(1.5)
                landscape.top_margin = landscape.bottom_margin = Cm(1.5)
                wide_layout[0] = True
            table = container.add_table(rows=len(source_rows), cols=columns)
            table.autofit = False
            available = 26.7 if wide_layout[0] else 16.5
            weights = [2] + [1] * (columns - 1) if columns >= 9 else [1] * columns
            for col, weight in zip(table.columns, weights):
                col.width = Cm(available * weight / sum(weights))
            for row_index, placement in enumerate(placements):
                for source_cell, col, width, height in placement:
                    cell = table.cell(row_index, col)
                    if width > 1 or height > 1:
                        cell = cell.merge(table.cell(min(row_index + height - 1, len(source_rows) - 1), col + width - 1))
                    cell.width = Cm(available * sum(weights[col:col + width]) / sum(weights))
                    border = "nil" if "border: 0" in source_cell.get("style", "") or "border:none" in source_cell.get("style", "") else "single"
                    borders = OxmlElement("w:tcBorders")
                    for edge in ("top", "left", "bottom", "right"):
                        item = OxmlElement("w:" + edge)
                        item.set(qn("w:val"), border)
                        item.set(qn("w:color"), "D9D9D9")
                        item.set(qn("w:sz"), "4")
                        borders.append(item)
                    cell._tc.get_or_add_tcPr().append(borders)
                    if source_cell.text and source_cell.text.strip():
                        cell.add_paragraph(source_cell.text)
                    for child in source_cell:
                        walk(cell, child)
                        if child.tail and child.tail.strip():
                            cell.add_paragraph(child.tail)
                    # Remove the unused initial cell paragraph, preserving a required final paragraph.
                    if len(cell.paragraphs) > 1 and not cell.paragraphs[0].text:
                        cell._tc.remove(cell.paragraphs[0]._p)
            # Short requisites tables should stay together instead of sending
            # only an account-number row to the next page.
            row_limit = int(self.data.get('keep_requisites_row_limit', 12)) if self.data.get('keep_requisites_together') else 8
            if len(source_rows) <= row_limit and len(normalize(element.text_content())) <= 1800:
                for row_index, row in enumerate(table.rows):
                    cant_split = OxmlElement('w:cantSplit')
                    row._tr.get_or_add_trPr().append(cant_split)
                    for cell in row.cells:
                        for p in cell.paragraphs:
                            p.paragraph_format.keep_with_next = row_index < len(table.rows) - 1

        def walk(container, element):
            if not isinstance(element.tag, str) or element.tag in {"style", "script"}:
                return
            if element.tag == "table":
                render_table(container, element)
            elif element.tag in {"p", "h1", "h2", "h3", "h4", "h5", "h6", "li"}:
                paragraph(container, element)
            elif element.tag in {"div", "section", "article", "ul", "ol"}:
                if element.text and element.text.strip():
                    container.add_paragraph(element.text)
                for child in element:
                    walk(container, child)
                    if child.tail and child.tail.strip():
                        container.add_paragraph(child.tail)
            else:
                paragraph(container, element)

        walk(document, tree)
        tail_count = int(self.data.get('keep_final_paragraphs_together', 0))
        if tail_count:
            for p in document.paragraphs[-tail_count:-1]:
                p.paragraph_format.keep_with_next = True
        body_children = list(document.element.body)
        if len(body_children) >= 2 and body_children[-2].tag == qn('w:tbl'):
            tail = document.add_paragraph()
            tail.paragraph_format.space_before = Pt(0)
            tail.paragraph_format.space_after = Pt(0)
            tail.paragraph_format.line_spacing = Pt(1)
            tail.paragraph_format.keep_with_next = False
            tail.add_run().font.size = Pt(1)
        from word_format import align_seals
        align_seals(document)
        buffer = io.BytesIO()
        document.save(buffer)
        return buffer.getvalue()


def sample_answers(spec):
    answers = {}
    for field in spec.fields:
        ident, label = field["id"], field["label"].lower()
        if ident in spec.optional:
            value = "-"
        elif field.get('choices'):
            value = field['choices'][0]
        elif "стир" in label:
            value = "123456789"
        elif "мфо" in label or "окед" in label:
            value = "00123"
        elif re.search(r"ҳисоб\s*рақам|ҳисоб-рақам", label) and "банк номи" not in label and "жойлашган" not in label:
            value = "20208000123456789012"
        elif label in {"шартнома тузилган сана", "шартнома тузилган вақт", "шартномани тузиш санаси"}:
            value = "14.10.2026"
        else:
            value = "ТЕСТ_" + ident
        answers[ident] = value
    return answers
