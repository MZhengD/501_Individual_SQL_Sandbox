from pathlib import Path
from docx import Document
from docx.shared import Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH
p=Path(__file__).resolve().parents[2]/'Report'/'DataRecon_Lite_Group_Report_DRAFT.docx'
d=Document(p)
# Add claim-level patent citation to the first prior-art paragraph.
for para in d.paragraphs:
    if para.text.startswith('Prior research distinguishes record linkage'):
        para.add_run(' The patent analysis compares rule-driven reconciliation, duplicate detection, token-based entity resolution, and database/table hashing (Godeby et al., 2005; Bodapati & Gunasekar, 2010; Thomas & Chowdhury, 2018; Kumar et al., 2020).')
        break
# Add references not yet present in the first report-generation pass.
extra=[
    'Goutam Adwant. (n.d.). SchemaGlow [Computer software]. GitHub. https://github.com/goutamadwant/schemaglow',
    'OpenRefine. (n.d.). Reconciling. https://openrefine.org/docs/manual/reconciling',
    'Simon Willison. (n.d.). csv-diff [Computer software]. GitHub. https://github.com/simonw/csv-diff',
]
existing='\n'.join(x.text for x in d.paragraphs)
for ref in extra:
    if ref.split('.')[0] not in existing:
        q=d.add_paragraph()
        q.paragraph_format.left_indent=__import__('docx').shared.Inches(.25)
        q.paragraph_format.first_line_indent=__import__('docx').shared.Inches(-.25)
        q.paragraph_format.space_after=Pt(2)
        r=q.add_run(ref);r.font.name='Arial';r.font.size=Pt(7.6)
d.save(p)
