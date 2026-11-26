"""Word standart shablonidan qoladigan dekorativ uslublarni tozalash."""
from docx.oxml.ns import qn


def align_seals(document):
    """Put paired standalone seal labels in one shared table row.

    Retain all preceding text, run formatting and cell widths. Skip vertically
    merged layouts, and single seal labels whose alignment is intentional.
    """
    import re
    from copy import deepcopy
    from docx.oxml import OxmlElement
    from docx.table import _Row
    from docx.shared import Pt
    seal=re.compile(r'^(?:му[ҳх]р|muhr|м\s*\.\s*[пў]\s*\.?|m\s*\.\s*[op]\s*\.?)$',re.I)
    def visit(table):
        for row in list(table.rows):
            cells=[];seen=set();found=[]
            for cell in row.cells:
                if cell._tc in seen:continue
                seen.add(cell._tc);cells.append(cell)
                for nested in cell.tables:visit(nested)
                if cell.tables:continue
                lines=cell.text.splitlines()
                while lines and not lines[-1].strip():lines.pop()
                if lines and seal.fullmatch(lines[-1].strip()):found.append((cell,lines[-1].strip()))
            if len(found)<2 or row._tr.xpath('.//w:vMerge'):continue
            if all(cell.text.strip()==label for cell,label in found):continue
            new_tr=OxmlElement('w:tr')
            trpr=OxmlElement('w:trPr');trpr.append(OxmlElement('w:cantSplit'));new_tr.append(trpr)
            for cell in cells:
                tc=OxmlElement('w:tc')
                if cell._tc.tcPr is not None:tc.append(deepcopy(cell._tc.tcPr))
                tc.append(OxmlElement('w:p'));new_tr.append(tc)
            row._tr.addnext(new_tr)
            new_cells=list(_Row(new_tr,table).cells);offset=0
            targets={cell._tc:label for cell,label in found}
            for cell in cells:
                target=new_cells[offset];offset+=int(cell._tc.tcPr.gridSpan.val) if cell._tc.tcPr is not None and cell._tc.tcPr.gridSpan is not None else 1
                if cell._tc not in targets:continue
                # Trim only the trailing seal and its whitespace. Keep every
                # non-empty paragraph and preserve formatting of surviving runs.
                remaining=len(cell.text.rstrip())-len(targets[cell._tc])
                remaining=len(cell.text[:remaining].rstrip())
                position=0
                for paragraph in list(cell.paragraphs):
                    original=paragraph.text;keep=max(0,min(len(original),remaining-position))
                    if position>remaining:
                        cell._tc.remove(paragraph._p)
                    elif keep<len(original):
                        # Text/br nodes preserve styles, including split runs.
                        left=keep
                        for node in list(paragraph._p.iter()):
                            if node.tag==qn('w:t'):
                                text=node.text or '';node.text=text[:left];left=max(0,left-len(text))
                            elif node.tag in {qn('w:br'),qn('w:tab'),qn('w:cr')}:
                                if left:left-=1
                                else:node.getparent().remove(node)
                    position+=len(original)+1
                for paragraph in cell.paragraphs:paragraph.paragraph_format.keep_with_next=True
                p=target.paragraphs[0]
                source=cell.paragraphs[-1]
                if source._p.pPr is not None:p._p.insert(0,deepcopy(source._p.pPr))
                run=p.add_run(targets[cell._tc])
                if source.runs and source.runs[0]._r.rPr is not None:run._r.insert(0,deepcopy(source.runs[0]._r.rPr))
                p.paragraph_format.space_before=Pt(12);p.paragraph_format.space_after=Pt(4)
                p.paragraph_format.keep_with_next=False
    for table in document.tables:visit(table)


def clean_styles(document):
    for border in list(document.styles.element.iter(qn('w:pBdr'))):
        border.getparent().remove(border)
    for name in ('Normal', 'Title', 'Heading 1', 'Heading 2'):
        style = document.styles[name]
        fonts = style.element.get_or_add_rPr().get_or_add_rFonts()
        for theme in ('asciiTheme', 'hAnsiTheme', 'eastAsiaTheme', 'cstheme', 'csTheme'):
            fonts.attrib.pop(qn('w:' + theme), None)
        for family in ('ascii', 'hAnsi', 'eastAsia', 'cs'):
            fonts.set(qn('w:' + family), 'Times New Roman')
