"""Build a draft individual report from the separate ambiguity study results."""
from __future__ import annotations
import json
from pathlib import Path
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
ROOT=Path(__file__).resolve().parents[2]
SUM=json.loads((ROOT/'Experiments/DataRecon/Individual_Study/individual_study_summary.json').read_text())
OUT=ROOT/'Report'/'Individual_Final_Report_DRAFT.docx'
NAVY='173B57';GREY='5B6570';RED='A33A3A';PALE='F4F7F9'

def style_doc(d):
 s=d.sections[0];s.top_margin=Inches(.7);s.bottom_margin=Inches(.7);s.left_margin=Inches(.8);s.right_margin=Inches(.8)
 n=d.styles['Normal'];n.font.name='Arial';n.font.size=Pt(10);n.paragraph_format.space_after=Pt(5);n.paragraph_format.line_spacing=1.05
 for name,size in [('Title',22),('Heading 1',13),('Heading 2',11)]:
  st=d.styles[name];st.font.name='Arial';st.font.size=Pt(size);st.font.bold=True;st.font.color.rgb=RGBColor.from_string(NAVY)
 f=s.footer.paragraphs[0];f.alignment=WD_ALIGN_PARAGRAPH.CENTER;r=f.add_run('DataRecon Lite — Individual Report Draft');r.font.name='Arial';r.font.size=Pt(8);r.font.color.rgb=RGBColor.from_string(GREY)

def para(d,text,bold=False,color=None,italic=False):
 p=d.add_paragraph();p.paragraph_format.widow_control=True;r=p.add_run(text);r.bold=bold;r.italic=italic;r.font.name='Arial';
 if color:r.font.color.rgb=RGBColor.from_string(color)
 return p

def table(d,headers,rows):
 t=d.add_table(rows=1,cols=len(headers));t.style='Table Grid';t.alignment=WD_TABLE_ALIGNMENT.CENTER
 for i,h in enumerate(headers):
  c=t.rows[0].cells[i];c.text=h
  sh=OxmlElement('w:shd');sh.set(qn('w:fill'),NAVY);c._tc.get_or_add_tcPr().append(sh)
  for p in c.paragraphs:
   for r in p.runs:r.bold=True;r.font.name='Arial';r.font.size=Pt(8);r.font.color.rgb=RGBColor(255,255,255)
 for row in rows:
  cells=t.add_row().cells
  for i,v in enumerate(row):
   cells[i].text=str(v)
   for p in cells[i].paragraphs:
    for r in p.runs:r.font.name='Arial';r.font.size=Pt(8.5)
 return t

def main():
 d=Document();style_doc(d)
 p=d.add_paragraph(style='Title');p.alignment=WD_ALIGN_PARAGRAPH.CENTER;p.add_run('DataRecon Lite — Individual Final Report')
 p=d.add_paragraph();p.alignment=WD_ALIGN_PARAGRAPH.CENTER;r=p.add_run('Draft based on a separate duplicate-key ambiguity study');r.font.name='Arial';r.font.size=Pt(12)
 para(d,'DRAFT — Complete personal attribution, course metadata, and approval before submission.',bold=True,color=RED)
 table(d,['Field','Complete before submission'],[
  ['Student name / ID','[Enter actual student name and ID]'],
  ['Group number / Section','[Enter actual course information]'],
  ['Individual research question','How does explicit duplicate-key quarantine affect false automatic matches compared with a direct Pandas outer merge?'],
  ['Scope approval','[Attach instructor/TA confirmation if DataRecon replaces SchemaGuard]'],
 ])
 d.add_heading('1. Introduction',level=1)
 para(d,'This individual study examines a narrow risk in CSV record reconciliation: when one data source contains a duplicate key and the other contains one record with that key, a direct join can produce an apparently valid pair even though the record identity is ambiguous. The study asks whether DataRecon Lite’s explicit duplicate-key quarantine reduces false automatic matches compared with a direct Pandas outer merge.')
 para(d,'The study is motivated by the general record-linkage and duplicate-detection literature (Fellegi & Sunter, 1969; Elmagarmid et al., 2007). It does not claim that the generated data represent a real customer or production dataset.')
 d.add_heading('2. Related work and method',level=1)
 para(d,'The comparison uses two deterministic methods. DataRecon forms normalized key groups, pairs only keys unique on both sides, marks a unique counterpart opposite a duplicate group as ambiguous, and never auto-pairs duplicate-key rows. The baseline applies a direct Pandas outer merge with the same key and comparison configuration but without duplicate-key quarantine. Pandas documents that duplicate keys may create many-to-many joins and null keys on both sides may match each other (Pandas Development Team, n.d.).')
 para(d,'The individual dataset is separate from the 60-case group benchmark. It contains 20 synthetic CSV pairs: ten with a duplicate key in Source A and ten with a duplicate key in Source B. Every case also contains five unique-key pairs. Ground Truth is generated from scenario construction, not from either tested method, and the source files are checked independently.')
 d.add_heading('3. Technical implementation and experiment design',level=1)
 para(d,'The experiment uses the existing DataRecon engine and the Pandas outer-merge adapter. Both methods receive the same source files, key column (`record_key`), comparison columns (`customer`, `amount`, `status`), and normalization settings. The principal outcome is false automatic match rate, defined as false predicted matched pairs divided by all predicted matched pairs. Secondary measures include pair Precision/Recall/F1, duplicate-group detection F1, ambiguous-counterpart detection F1, and exact-case correctness.')
 para(d,'Reproduction commands: `python Code/scripts/generate_individual_study.py` followed by `python Code/scripts/run_individual_study.py`. Raw per-case predictions and summary values are retained under `Experiments/DataRecon/Individual_Study/`.')
 d.add_heading('4. Results and analysis',level=1)
 dr=SUM['DataRecon'];pd=SUM['PandasOuterMerge']
 table(d,['Metric','DataRecon','Pandas outer-merge'],[
  ['Cases',dr['cases'],pd['cases']],
  ['Mean pair Precision',f"{dr['mean_pair_precision']:.4f}",f"{pd['mean_pair_precision']:.4f}"],
  ['Mean pair Recall',f"{dr['mean_pair_recall']:.4f}",f"{pd['mean_pair_recall']:.4f}"],
  ['Mean pair F1',f"{dr['mean_pair_f1']:.4f}",f"{pd['mean_pair_f1']:.4f}"],
  ['Mean false automatic match rate',f"{dr['mean_false_automatic_match_rate']:.4f}",f"{pd['mean_false_automatic_match_rate']:.4f}"],
  ['Exact cases correct',f"{dr['exact_cases_correct']}/{dr['cases']}",f"{pd['exact_cases_correct']}/{pd['cases']}"],
  ['Mean duplicate detection F1',f"{dr['duplicate_detection_f1_mean']:.4f}",f"{pd['duplicate_detection_f1_mean']:.4f}"],
  ['Mean ambiguous detection F1',f"{dr['ambiguous_detection_f1_mean']:.4f}",f"{pd['ambiguous_detection_f1_mean']:.4f}"],
 ])
 if (ROOT/'Report/Figures/individual_ambiguity_study.png').exists():
  d.add_picture(str(ROOT/'Report/Figures/individual_ambiguity_study.png'),width=Inches(6.0))
  p=d.add_paragraph('Figure 1. Duplicate-key ambiguity metrics on the 20-case synthetic individual study.');p.alignment=WD_ALIGN_PARAGRAPH.CENTER
 para(d,'The results show how the explicit duplicate-key policy affects this controlled set. DataRecon does not pair the duplicated key and reports the unique opposite-side record as ambiguous. The direct outer merge produces additional pairs from the duplicate key and therefore a higher false automatic match rate. The exact values above are generated from the packaged experiment output; they must not be generalised beyond the synthetic scenarios.')
 d.add_heading('5. Discussion and limitations',level=1)
 para(d,'The study isolates duplicate-key ambiguity rather than evaluating all possible reconciliation problems. The dataset is synthetic, small, and authored from a known scenario specification. It does not measure real-user behaviour, natural data corruption, varying identifier quality, or commercial systems. The direct Pandas baseline is intentionally simple and is not representative of all possible Pandas-based reconciliation implementations. The experiment also does not prove that DataRecon is universally superior or production-ready.')
 d.add_heading('6. Conclusion',level=1)
 para(d,'For the controlled duplicate-key cases in this individual study, the evidence indicates that explicit quarantine prevents false automatic pairings that a direct outer merge can create. This supports the narrower design decision to expose duplicate-key ambiguity for human review instead of forcing a match. The conclusion applies only to the tested synthetic cases.')
 d.add_heading('Attribution and AI assistance',level=1)
 para(d,'Complete this section truthfully before submission. The supplied project was previously designated to use DSH / DeepSeek V4.1 Flash as the primary coding environment. This package build also used GPT-6-assisted code and experiment-script edits. OpenCode was configured as a read-only reviewer in the proposed workflow, but no OpenCode audit transcript is included in this package. The student must describe which work they personally performed, what they accepted or changed, and the actual AI assistance used. Do not attribute AI-generated code directly to the student without disclosure.',color=RED)
 d.add_heading('References',level=1)
 refs=[
  'Elmagarmid, A. K., Ipeirotis, P. G., & Verykios, V. S. (2007). Duplicate record detection: A survey. IEEE Transactions on Knowledge and Data Engineering, 19(1), 1–16. https://doi.org/10.1109/TKDE.2007.250581',
  'Fellegi, I. P., & Sunter, A. B. (1969). A theory for record linkage. Journal of the American Statistical Association, 64(328), 1183–1210. https://doi.org/10.1080/01621459.1969.10501049',
  'Pandas Development Team. (n.d.). pandas.merge. pandas documentation. https://pandas.pydata.org/docs/reference/api/pandas.merge.html'
 ]
 for text in refs:
  p=d.add_paragraph();p.paragraph_format.left_indent=Inches(.25);p.paragraph_format.first_line_indent=Inches(-.25);r=p.add_run(text);r.font.name='Arial';r.font.size=Pt(8)
 para(d,'This is a draft starter. Confirm that the individual research question is accepted under the course template, complete the personal contribution statement, and verify every result and citation before submission.',italic=True,color=RED)
 d.save(OUT)
 print(OUT)
if __name__=='__main__':main()
