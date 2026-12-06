"""Validate the current DataRecon project package before ZIP export."""
from __future__ import annotations
import json, subprocess, sys, csv
from pathlib import Path
from docx import Document
from pptx import Presentation
ROOT=Path(__file__).resolve().parents[2]
checks=[]
def check(label, ok, detail=''):
    checks.append((label,bool(ok),detail))

def must(path): return (ROOT/path).exists()
required=[
 'README.md','AGENTS.md','Proposal/SchemaGuard_Official_Proposal_2.0.docx',
 'Proposal/DATARECON_SCOPE_CHANGE_REQUEST_DRAFT.docx','Proposal/DATARECON_PROJECT_PROPOSAL_v1.0_DRAFT.docx',
 'Course_Requirements/CDT501_Report_Writing_Guide.docx',
 'Docs/DATARECON_STAGE_PROMPTS.md','Docs/DATARECON_TECHNICAL_SPEC.md',
 'Docs/DATARECON_PATENT_COMPARISON.md','Docs/RESEARCH_SOURCE_REGISTER.csv',
 'Code/app.py','Code/src/datarecon/engine.py','Code/src/datarecon/reports.py','Code/src/datarecon/exports.py',
 'Code/requirements.txt','Code/check.sh','Code/check_core.sh',
 'Dataset/DataRecon_Benchmark/Metadata/manifest.csv','Dataset/DataRecon_Individual_Study/Metadata/manifest.csv',
 'Experiments/DataRecon/Evaluation_Results/benchmark_summary.json',
 'Experiments/DataRecon/Individual_Study/individual_study_summary.json',
 'Report/DataRecon_Lite_Group_Report_DRAFT.docx','Report/Individual_Final_Report_DRAFT.docx',
 'Presentation/DataRecon_Lite_Presentation_DRAFT.pptx','Presentation/DataRecon_Lite_CDT501_Presentation_FINAL.pptx','Presentation/Speaker_Notes.docx',
 'Docs/DATARECON_FINAL_READINESS.md'
]
missing=[x for x in required if not must(x)]
check('Required project files',not missing,', '.join(missing) if missing else f'{len(required)} required files exist')
# Validate documents can be opened.
docx_files=list((ROOT/'Proposal').glob('*.docx'))+list((ROOT/'Report').glob('*.docx'))+list((ROOT/'Presentation').glob('*.docx'))
docx_ok=[]
for p in docx_files:
    try: Document(p);docx_ok.append(p.name)
    except Exception as e: checks.append((f'DOCX {p.name}',False,str(e)))
check('DOCX validation',len(docx_ok)==len(docx_files),f'{len(docx_ok)}/{len(docx_files)} open successfully')
pptx_files=[p for p in (ROOT/'Presentation').glob('*.pptx') if not p.name.startswith('~$')]
ppt_detail=[]
for p in pptx_files:
    try:
        prs=Presentation(p);ppt_detail.append((p.name,len(prs.slides)))
    except Exception as e: checks.append((f'PPTX {p.name}',False,str(e)))
check('PPTX validation',bool(ppt_detail) and all(n>=10 for _,n in ppt_detail),str(ppt_detail))
# Benchmark manifest and summary.
manifest=list(csv.DictReader((ROOT/'Dataset/DataRecon_Benchmark/Metadata/manifest.csv').open(encoding='utf-8')))
check('Group benchmark manifest',len(manifest)==60,f'{len(manifest)} formal case pairs')
ind=list(csv.DictReader((ROOT/'Dataset/DataRecon_Individual_Study/Metadata/manifest.csv').open(encoding='utf-8')))
check('Individual-study manifest',len(ind)==20,f'{len(ind)} individual-study case pairs')
# Core code compilation.
cp=subprocess.run([sys.executable,'-m','compileall','-q','Code/src','Code/scripts','Code/benchmarks','Code/app.py'],cwd=ROOT,capture_output=True,text=True)
check('Python compileall',cp.returncode==0,(cp.stderr or cp.stdout)[-500:])
# Dataset checkers.
for name,cmd in [('Formal dataset integrity',[sys.executable,'Code/scripts/check_datarecon_dataset.py']),('Individual study integrity',[sys.executable,'Code/scripts/check_individual_study.py'])]:
    r=subprocess.run(cmd,cwd=ROOT,capture_output=True,text=True,env={**__import__('os').environ,'PYTHONPATH':f'{ROOT}/Code/src:{ROOT}/Code'})
    check(name,r.returncode==0,(r.stdout+r.stderr)[-500:])
# Test log markers.
corelog=ROOT/'Experiments/DataRecon/Logs/datarecon_core_tests_final.log'
core_text=''
if corelog.exists():
    raw=corelog.read_bytes()
    for encoding in ('utf-8-sig','utf-16'):
        try:
            core_text=raw.decode(encoding)
            break
        except UnicodeError:
            continue
core_lines=[line for line in core_text.splitlines() if line.strip()]
core_ok=bool(core_text) and 'passed' in core_text.lower() and 'failed' not in core_text.lower()
check('Core test log',core_ok,core_lines[-1] if core_lines else 'missing/empty')
# Report and slides are part of the required package.
check('Report and presentation packaged',
      (ROOT/'Report/DataRecon_Lite_Group_Report_DRAFT.docx').is_file() and (ROOT/'Presentation/DataRecon_Lite_CDT501_Presentation_FINAL.pptx').is_file(),
      'Group report and presentation files are present')
lines=['# Package Validation Report','','Validation is file/runtime integrity checking only; it does not mean the course submission is approved or complete.','']
for label,ok,detail in checks:
    lines.append(f"- {'PASS' if ok else 'FAIL'} — **{label}**: {detail}")
lines.append('')
lines.append(f"Overall: {'PASS' if all(x[1] for x in checks) else 'CHECK REQUIRED'} ({sum(x[1] for x in checks)}/{len(checks)} checks passed).")
(ROOT/'Docs/PACKAGE_VALIDATION_REPORT.md').write_text('\n'.join(lines),encoding='utf-8')
print('\n'.join(lines))