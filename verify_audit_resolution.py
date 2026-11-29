"""Check corrected manuscript/report against the frozen audit resolution evidence."""
from pathlib import Path
import json
import re
import subprocess
from zipfile import ZipFile
from xml.etree import ElementTree as ET

from run_audit_resolution import verify
from src.xai_ids.audit_resolution import EVIDENCE_SNAPSHOT

ROOT=Path(__file__).resolve().parent


def main():
    tables,overlap=verify(ROOT)
    source=(ROOT/'paper/journal/main.tex').read_text(encoding='utf-8')
    if 'dc61046' in source or EVIDENCE_SNAPSHOT not in source:
        raise ValueError('Paper still cites the obsolete evidence snapshot')
    for path in ('outputs/masking_budget_20261129/contrasts.csv',
                 'outputs/audit_resolution_20261130/scenario_overlap.json'):
        subprocess.run(['git','cat-file','-e',f'{EVIDENCE_SNAPSHOT}:{path}'],cwd=ROOT,check=True)
    for label in ('training-composition','purge-composition','error-coverage','scenario-overlap'):
        if source.count(r'\label{tab:'+label+'}')!=1 or r'\ref{tab:'+label+'}' not in source:
            raise ValueError('Missing or unreferenced audit table: '+label)
    for text in ('0--2 errors','99.18--100', '6,856 benign records and no attacks',
                 'eight dataset/task/model settings','inherited from earlier CIC/UNSW',
                 'importance-ordered columns','not the unpurged source distribution','40,259 full records'):
        if text not in source:raise ValueError('Missing manuscript qualification: '+text)
    for text in (r'Bah\c{s}i',r'N\~{o}mm',r"Berr\'{i}os"):
        if text not in source:raise ValueError('Reference diacritics missing')
    report=ROOT/'output/report/CSE498R_Final_Report.docx'
    with ZipFile(report) as z:
        xml=ET.fromstring(z.read('word/document.xml'))
    ns={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
    text=' '.join(t.text or '' for t in xml.findall('.//w:t',ns))
    if len(xml.findall('.//w:tbl',ns))!=22:raise ValueError('Report lacks the four new audit tables')
    for value in ('40,259','benign-depleted','99.18','0–2 errors',EVIDENCE_SNAPSHOT):
        if value not in text:raise ValueError('Report lacks corrected evidence: '+value)
    for stale in ('dc61046','Rajesh Palit','Raw class mix is preserved in expectation'):
        if stale in text:raise ValueError('Stale report content: '+stale)
    if not all(n in text for n in ('2221173042','2231774642','2231639642','30 November 2026')):
        raise ValueError('User-confirmed report identity changed')
    print('Audit resolution verified: all fold compositions, 24 explanation cohorts, '
          'three raw scenario comparisons, corrected source snapshot and both documents.')


if __name__=='__main__':main()
