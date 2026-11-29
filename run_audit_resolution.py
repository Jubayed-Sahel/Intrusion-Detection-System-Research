"""Reconstruct reporting corrections from frozen study artifacts without refitting."""
import argparse
import csv
import hashlib
import json
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT / 'outputs/audit_resolution_20261130'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def reconstruct(root=ROOT):
    inputs = {}
    def read(name, json_file=False):
        path = root / name
        inputs[name] = sha(path)
        if json_file:
            return json.loads(path.read_text(encoding='utf-8'))
        with path.open(newline='', encoding='utf-8') as stream:
            return list(csv.DictReader(stream))
    manifest = read('outputs/recent2025/run_manifest.json', True)
    sampled = manifest['sources']['GeNIS2025']['sampled_label_counts']
    scale = read('outputs/training_scale/metrics.csv')
    training = []
    purge = []
    for fold in range(1, 9):
        selected = sorted((r for r in scale if int(r['fold']) == fold and r['model']=='random_forest'),
                          key=lambda r:int(r['train_rows']))
        if [int(r['train_rows']) for r in selected] != [10000,40000,160000]:
            raise ValueError('Training-size coverage changed')
        row = dict(fold=fold)
        for r in selected:
            row['benign_'+r['train_rows']] = int(r['train_rows'])-int(r['train_attacks'])
        row['raw_test_benign'] = int(selected[0]['benign'])
        training.append(row)
        audit = read(f'outputs/source_holdout_20261108/folds/GeNIS2025_fold{fold:02d}/split_audit.json',True)
        tr,te=audit['raw_train_label_support'],audit['raw_test_label_support']
        removed = {k:sampled[k]-tr.get(k,0)-te.get(k,0) for k in sampled}
        if any(n<0 for n in removed.values()) or sum(removed.values())!=audit['purged_train_rows']:
            raise ValueError('Purge arithmetic differs')
        purge.append(dict(fold=fold,purged_rows=audit['purged_train_rows'],
                          purged_benign=removed['benign'],purged_attacks=sum(v for k,v in removed.items() if k!='benign'),
                          retained_training_benign=tr['benign'],
                          available_training_benign=sampled['benign']-te.get('benign',0)))
    unique={}
    for r in read('outputs/recent2025/fidelity.csv'):
        if r['explainer']!='TreeSHAP':continue
        key=tuple(r[k] for k in ('dataset','task','model','model_seed','explanation_id'))
        if key in unique and unique[key]!=r['correct']:raise ValueError('Inconsistent repeated record')
        unique[key]=r['correct']
    cohorts=defaultdict(lambda:[0,0])
    for key,correct in unique.items():
        cohorts[key[:4]][0]+=1;cohorts[key[:4]][1]+=correct=='0'
    if len(cohorts)!=24 or any(n!=100 for n,_ in cohorts.values()):raise ValueError('Cohort coverage differs')
    coverage=[]
    matrices=defaultdict(list)
    for r in read('outputs/recent2025/confusion_matrices.csv'):
        matrices[tuple(r[k] for k in ('dataset','task','model','seed'))].append(r)
    predictive={tuple(r[k] for k in ('dataset','task','model','seed')):r
                for r in read('outputs/recent2025/predictive_metrics.csv')}
    for key,(n,errors) in sorted(cohorts.items()):
        dataset,task,model,seed=key
        cm=matrices[key]
        if any((r['dataset'],r['task'],r['model'],r['seed'])!=key for r in cm):raise ValueError('Context mismatch')
        metric=predictive[key]
        total=int(metric['test_rows'])
        implied_errors=total*(1-float(metric['accuracy']))
        available=round(implied_errors)
        if abs(implied_errors-available)>1e-7:raise ValueError('Accuracy does not reconstruct an integer count')
        if cm and (sum(int(r['count']) for r in cm)!=total or
                   sum(int(r['count']) for r in cm if r['actual_class']!=r['predicted_class'])!=available):
            raise ValueError('Confusion matrix and accuracy disagree')
        coverage.append(dict(dataset=dataset,task=task,model=model,seed=int(seed),
                             explained_records=n,explained_errors=errors,test_records=total,test_errors=available))
    inputs['run_audit_resolution.py']=sha(root/'run_audit_resolution.py')
    return {'training_benign.csv':training,'purge_by_fold.csv':purge,'explanation_coverage.csv':coverage},inputs


def verify(root=ROOT):
    directory=root/'outputs/audit_resolution_20261130'
    manifest=json.loads((directory/'manifest.json').read_text())
    tables,inputs=reconstruct(root)
    if inputs!=manifest['inputs']:raise ValueError('Reporting input coverage or hash changed')
    for name,rows in tables.items():
        with (directory/name).open(newline='') as f:actual=list(csv.DictReader(f))
        expected=[{k:str(v) for k,v in row.items()} for row in rows]
        if actual!=expected or sha(directory/name)!=manifest['outputs'][name]:raise ValueError(name)
    overlap=json.loads((directory/'scenario_overlap.json').read_text())
    if sha(root/'run_scenario_overlap.py')!=overlap['runner_sha256']:raise ValueError('Raw overlap runner changed')
    if sha(root/'src/xai_ids/recent_data.py')!=overlap['preparation_source_sha256']:raise ValueError('Predictor exclusions changed')
    if sha(directory/'scenario_overlap.json')!=manifest['outputs']['scenario_overlap.json']:raise ValueError('Overlap evidence changed')
    expected_archive=json.loads((root/'outputs/training_scale/manifest.json').read_text())['archive_sha256']
    if overlap['archive_sha256']!=expected_archive:raise ValueError('Raw overlap archive identity differs')
    if [r['scenario'] for r in overlap['scenarios']]!=[3,4,5] or len(overlap['pairs'])!=3:raise ValueError('Raw overlap coverage differs')
    return tables,overlap


def run():
    tables,inputs=reconstruct()
    OUT.mkdir(parents=True,exist_ok=True)
    for name,rows in tables.items():
        with (OUT/name).open('w',newline='',encoding='utf-8') as f:
            w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    outputs={n:sha(OUT/n) for n in [*tables,'scenario_overlap.json']}
    (OUT/'manifest.json').write_text(json.dumps(dict(date_local='2026-11-30',inputs=inputs,outputs=outputs,
        scope='Reporting correction and exact raw-field overlap; no altered split, class rebalance or refit'),indent=2))
    verify()
    print('Audit reporting tables and source hashes verified')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--verify',action='store_true')
    if p.parse_args().verify:verify();print('Audit resolution evidence verified')
    else:run()
