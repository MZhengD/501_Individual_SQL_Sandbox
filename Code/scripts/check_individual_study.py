"""Independently validate the individual duplicate-key study labels; does not import DataRecon."""
from __future__ import annotations
import csv,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
DATA=ROOT/'Dataset'/'DataRecon_Individual_Study'

def norm(v,trim=True,casefold=False):
    x='' if v is None else str(v)
    if trim:x=x.strip()
    if casefold:x=x.casefold()
    return x

def read_csv(p):
    with p.open(newline='',encoding='utf-8') as f:return list(csv.DictReader(f))

def check_case(entry):
    a=read_csv(ROOT/entry['source_a']);b=read_csv(ROOT/entry['source_b'])
    gt=json.loads((ROOT/entry['ground_truth']).read_text(encoding='utf-8'))
    assert gt['case_id']==entry['case_id']
    keys=gt['key_columns'];cfg=gt['configuration'];trim=cfg.get('trim_whitespace',True);cf=cfg.get('case_insensitive_keys',False)
    def buckets(rows):
        out={};missing=set()
        for i,row in enumerate(rows,1):
            k=tuple(norm(row.get(col,''),trim,cf) for col in keys)
            if any(x=='' for x in k):missing.add(i)
            else:out.setdefault(k,[]).append(i)
        return out,missing
    ba,ma=buckets(a);bb,mb=buckets(b)
    da={(k,tuple(v)) for k,v in ba.items() if len(v)>1};db={(k,tuple(v)) for k,v in bb.items() if len(v)>1}
    eda={(tuple(x['key']),tuple(x['row_numbers'])) for x in gt['expected_duplicate_groups_a']}
    edb={(tuple(x['key']),tuple(x['row_numbers'])) for x in gt['expected_duplicate_groups_b']}
    assert da==eda and db==edb
    assert ma==set(gt['expected_missing_keys_a']) and mb==set(gt['expected_missing_keys_b'])
    expected={tuple(x['key']):(x['row_a'],x['row_b']) for x in gt['expected_matches']}
    actual={}
    ambiguous_a=set();ambiguous_b=set()
    for k in set(ba)|set(bb):
        ar=ba.get(k,[]);br=bb.get(k,[])
        if len(ar)>1 or len(br)>1:
            if len(ar)==1 and len(br)>1:ambiguous_a.add(ar[0])
            if len(br)==1 and len(ar)>1:ambiguous_b.add(br[0])
            continue
        if len(ar)==1 and len(br)==1:actual[k]=(ar[0],br[0])
    assert actual==expected
    assert ambiguous_a==set(gt['expected_ambiguous_a'])
    assert ambiguous_b==set(gt['expected_ambiguous_b'])
    assert len(a)==gt['source_a_rows'] and len(b)==gt['source_b_rows']
    return len(a),len(b)

def main():
    manifest=list(csv.DictReader((DATA/'Metadata'/'manifest.csv').open(encoding='utf-8')))
    assert len(manifest)==20
    total_a=total_b=0
    for entry in manifest:
        ra,rb=check_case(entry);total_a+=ra;total_b+=rb
    print(f'PASS: {len(manifest)} cases; Source A records={total_a}; Source B records={total_b}; Ground Truth independent structural check.')
if __name__=='__main__':main()
