"""Exact CSV-field overlap of GeNIS scenarios 3--5; no model fitting."""
import csv
import hashlib
import io
import itertools
import json
from collections import Counter
from pathlib import Path
import zipfile

from src.xai_ids.recent_data import GENIS_EXCLUDE

ROOT = Path(__file__).resolve().parent
OUT = ROOT / 'outputs/audit_resolution_20261130'
ARCHIVE = ROOT / 'data/official/14919237/3-scenarios.zip'


def sha(path):
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda: stream.read(8 * 1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()


def run():
    expected = json.loads((ROOT / 'outputs/training_scale/manifest.json').read_text())
    if sha(ARCHIVE) != expected['archive_sha256']:
        raise ValueError('Official archive differs from frozen training-size input')
    groups, records = {}, []
    with zipfile.ZipFile(ARCHIVE) as archive:
        for scenario in (3, 4, 5):
            name = expected['members'][scenario - 1]
            full, predictors = Counter(), Counter()
            labels = Counter()
            with io.TextIOWrapper(archive.open(name), encoding='utf-8-sig', newline='') as stream:
                reader = csv.reader(stream)
                columns = next(reader)
                order = sorted(range(len(columns)), key=lambda i: columns[i])
                selected = [i for i in order if columns[i] not in GENIS_EXCLUDE]
                label = columns.index('CategoryLabel')
                for row in reader:
                    if len(row) != len(columns):
                        raise ValueError(f'Malformed row in {name}')
                    labels[row[label].strip()] += 1
                    for indices, counts in ((order, full), (selected, predictors)):
                        value = json.dumps([row[i] for i in indices], ensure_ascii=False,
                                           separators=(',', ':')).encode('utf-8')
                        counts[hashlib.sha256(value).digest()] += 1
            record = dict(scenario=scenario, member=name, rows=sum(full.values()),
                          labels=dict(labels), full_columns=[columns[i] for i in order],
                          predictor_columns=[columns[i] for i in selected],
                          unique_full_records=len(full), unique_predictor_patterns=len(predictors))
            records.append(record)
            groups[scenario] = (full, predictors)
            print(f'Scenario {scenario}: {record["rows"]:,} rows scanned', flush=True)
    pairs = []
    for a, b in itertools.combinations((3, 4, 5), 2):
        if records[a-3]['full_columns'] != records[b-3]['full_columns']:
            raise ValueError('Column identities differ')
        values = dict(left=a, right=b)
        for i, name in enumerate(('full_records', 'predictor_patterns')):
            left, right = groups[a][i], groups[b][i]
            values[name] = dict(shared_unique=len(left.keys() & right.keys()),
                                shared_rows_multiplicity=sum((left & right).values()),
                                left_matching_rows=sum(n for k, n in left.items() if k in right),
                                right_matching_rows=sum(n for k, n in right.items() if k in left))
        pairs.append(values)
    result = dict(date_local='2026-11-30', archive_sha256=expected['archive_sha256'],
                  runner_sha256=sha(Path(__file__)), scenarios=records, pairs=pairs,
                  preparation_source_sha256=sha(ROOT / 'src/xai_ids/recent_data.py'),
                  method='SHA256 of JSON arrays of CSV field strings, columns sorted by name; '
                         'full records and candidate predictors before fold-local constant filtering',
                  limitations='Exact field-string equality only; no numeric-tolerance or approximate '
                              'matching, no proof of independent generation, no new split or model fitting')
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'scenario_overlap.json').write_text(json.dumps(result, indent=2), encoding='utf-8')
    print(json.dumps(pairs, indent=2))


if __name__ == '__main__':
    run()
