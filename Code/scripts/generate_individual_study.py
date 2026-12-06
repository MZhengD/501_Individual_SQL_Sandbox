"""Create an independent duplicate-key ambiguity study for the Individual Report.

The generator does not import or invoke the DataRecon reconciliation engine.
"""
from __future__ import annotations
import csv, json, hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'Dataset'/'DataRecon_Individual_Study'
FORMAL=OUT/'Formal'; GT=OUT/'Ground_Truth'; META=OUT/'Metadata'

def write_csv(path, rows):
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=['record_key','customer','amount','status'],lineterminator='\n');w.writeheader();w.writerows(rows)

def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def main():
    FORMAL.mkdir(parents=True,exist_ok=True);GT.mkdir(parents=True,exist_ok=True);META.mkdir(parents=True,exist_ok=True)
    manifest=[]
    for i in range(1,21):
        case=f'IND-{i:03d}'
        side='A' if i<=10 else 'B'
        dup_count=2+((i-1)%3)
        unique_count=5
        a=[];b=[];matches=[]
        # Use different row ordering patterns to ensure row references are not fixed positions.
        for j in range(1,unique_count+1):
            row={'record_key':f'{case}-U{j:02d}','customer':f'Customer-{j:02d}','amount':f'{100+j*3:.2f}','status':'PAID' if j%2 else 'PENDING'}
            a.append(dict(row));b.append(dict(row))
        duplicate_key=f'{case}-DUP'
        counterpart={'record_key':duplicate_key,'customer':'Duplicate-Customer','amount':'77.00','status':'OPEN'}
        duplicate_rows=[]
        for n in range(dup_count):
            r=dict(counterpart);r['customer']=f'Duplicate-Customer-{n+1}'
            duplicate_rows.append(r)
        if side=='A':
            a.extend(duplicate_rows);b.append(dict(counterpart))
        else:
            a.append(dict(counterpart));b.extend(duplicate_rows)
        # Reorder selected records deterministically while preserving manifest row positions.
        if i%2==0:
            a=a[::2]+a[1::2]
            b=b[1::2]+b[::2]
        a_path=FORMAL/f'{case}_source_a.csv';b_path=FORMAL/f'{case}_source_b.csv'
        write_csv(a_path,a);write_csv(b_path,b)
        pos_a={row['record_key']:idx for idx,row in enumerate(a,1) if '-U' in row['record_key']}
        pos_b={row['record_key']:idx for idx,row in enumerate(b,1) if '-U' in row['record_key']}
        for j in range(1,unique_count+1):
            key=f'{case}-U{j:02d}'
            matches.append({'key':[key],'row_a':pos_a[key],'row_b':pos_b[key],'status':'IDENTICAL','differences':[]})
        dup_rows_a=[idx for idx,row in enumerate(a,1) if row['record_key']==duplicate_key]
        dup_rows_b=[idx for idx,row in enumerate(b,1) if row['record_key']==duplicate_key]
        gt={
            'case_id':case,
            'category':f'duplicate_in_{side.lower()}',
            'source_a_rows':len(a),'source_b_rows':len(b),
            'key_columns':['record_key'],
            'compare_columns':['customer','amount','status'],
            'configuration':{'trim_whitespace':True,'case_insensitive_keys':False,'case_insensitive_values':False},
            'expected_matches':matches,
            'expected_only_in_a':[],'expected_only_in_b':[],
            'expected_duplicate_groups_a':([{'key':[duplicate_key],'row_numbers':dup_rows_a}] if len(dup_rows_a)>1 else []),
            'expected_duplicate_groups_b':([{'key':[duplicate_key],'row_numbers':dup_rows_b}] if len(dup_rows_b)>1 else []),
            'expected_missing_keys_a':[],'expected_missing_keys_b':[],
            'expected_ambiguous_a':([dup_rows_a[0]] if side=='B' else []),
            'expected_ambiguous_b':([dup_rows_b[0]] if side=='A' else []),
            'study_note':'Independent controlled case for the duplicate-key quarantine individual study; Ground Truth authored from generator construction, not engine output.'
        }
        gt_path=GT/f'{case}.json';gt_path.write_text(json.dumps(gt,indent=2),encoding='utf-8')
        manifest.append({'case_id':case,'category':gt['category'],'source_a':str(a_path.relative_to(ROOT)),'source_b':str(b_path.relative_to(ROOT)),'ground_truth':str(gt_path.relative_to(ROOT)),'duplicate_side':side,'duplicate_count':dup_count})
    with (META/'manifest.csv').open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=list(manifest[0]),lineterminator='\n');w.writeheader();w.writerows(manifest)
    sums=[]
    for p in sorted(list(FORMAL.glob('*.csv'))+list(GT.glob('*.json'))+[META/'manifest.csv']):
        sums.append(f'{digest(p)}  {p.relative_to(ROOT).as_posix()}')
    (META/'SHA256SUMS.txt').write_text('\n'.join(sums)+'\n',encoding='utf-8')
    (OUT/'DATASET_README.md').write_text(
        '# Individual Study Dataset\n\n20 synthetic CSV pairs: 10 duplicate-in-A and 10 duplicate-in-B cases. Each case contains five valid unique-key matches and one duplicated key group on one side with a unique counterpart on the other. This dataset is separate from the 60-case group benchmark. Ground Truth is authored from scenario construction and is not generated by the DataRecon engine.\n',encoding='utf-8')
    print(f'Generated {len(manifest)} individual-study pairs.')

if __name__=='__main__': main()
