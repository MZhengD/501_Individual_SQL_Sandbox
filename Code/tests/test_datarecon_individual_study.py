from __future__ import annotations
import json
from pathlib import Path
import csv

ROOT=Path(__file__).resolve().parents[2]
STUDY=ROOT/'Dataset'/'DataRecon_Individual_Study'
OUT=ROOT/'Experiments'/'DataRecon'/'Individual_Study'


def test_individual_study_is_separate_and_has_twenty_cases():
    rows=list(csv.DictReader((STUDY/'Metadata'/'manifest.csv').open(encoding='utf-8')))
    assert len(rows)==20
    assert sum(r['category']=='duplicate_in_a' for r in rows)==10
    assert sum(r['category']=='duplicate_in_b' for r in rows)==10
    assert not (STUDY/'Formal').resolve().is_relative_to((ROOT/'Dataset'/'DataRecon_Benchmark'/'Formal').resolve())


def test_individual_study_ground_truth_is_present_and_independent():
    for row in csv.DictReader((STUDY/'Metadata'/'manifest.csv').open(encoding='utf-8')):
        gt=json.loads((ROOT/row['ground_truth']).read_text(encoding='utf-8'))
        assert gt['case_id']==row['case_id']
        assert len(gt['expected_matches'])==5
        assert gt['expected_ambiguous_a'] or gt['expected_ambiguous_b']


def test_individual_study_results_show_duplicate_quarantine_effect():
    summary=json.loads((OUT/'individual_study_summary.json').read_text(encoding='utf-8'))
    datarecon=summary['DataRecon']; baseline=summary['PandasOuterMerge']
    assert datarecon['cases']==20 and baseline['cases']==20
    assert datarecon['exact_cases_correct']==20
    assert datarecon['mean_false_automatic_match_rate']==0
    assert baseline['mean_false_automatic_match_rate']>0
