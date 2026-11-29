"""Data-driven journal corrections responding to the 29 November audit."""
from collections import defaultdict
import json
from run_audit_resolution import verify

EVIDENCE_SNAPSHOT = 'fdc2039d16a389a205ec4d17da8db1e5ac69e474'


def table(label, caption, headers, rows):
    columns = 'l' + 'r' * (len(headers)-1)
    return '\n'.join([
        r'\begin{table}[!t]\centering',r'\caption{'+caption+'}',r'\label{'+label+'}',
        r'\footnotesize\setlength{\tabcolsep}{2pt}\renewcommand{\arraystretch}{1.10}',
        r'\begin{tabular}{'+columns+r'}\toprule',
        ' & '.join(r'\textbf{'+h+'}' for h in headers)+r' \\\midrule',
        *(' & '.join(str(v) for v in row)+r' \\' for row in rows),
        r'\bottomrule\end{tabular}\end{table}',
    ])


def additions(root):
    tables,overlap=verify(root)
    train=tables['training_benign.csv'];purge=tables['purge_by_fold.csv']
    training_table=table('tab:training-composition','Benign training counts after purging by held-out scenario',
        ['Fold','10k','40k','160k','Test benign'],
        [[r['fold'],r['benign_10000'],r['benign_40000'],r['benign_160000'],f"{r['raw_test_benign']:,}"] for r in train])
    purge_table=table('tab:purge-composition','Capped GeNIS purge composition and retained benign training rows',
        ['Fold','Purged','Benign purged','Benign train / available'],
        [[r['fold'],r['purged_rows'],f"{100*r['purged_benign']/r['purged_rows']:.2f}\\%",
          f"{r['retained_training_benign']} / {r['available_training_benign']}"] for r in purge])
    grouped=defaultdict(dict)
    for r in tables['explanation_coverage.csv']:
        grouped[(r['dataset'],r['task'],r['model'])][r['seed']]=r
    error_rows=[]
    for (dataset,task,model),seeds in sorted(grouped.items()):
        label=dataset.replace('2025','')+' '+('Bin' if task=='binary' else 'Multi')+' '+('RF' if model=='random_forest' else 'XGB')
        error_rows.append([label,*[f"{seeds[s]['explained_errors']} ({seeds[s]['test_errors']})" for s in (42,52,62)]])
    error_table=table('tab:error-coverage','Errors among 100 explained records with full-test errors in parentheses',
                      ['Setting','Seed 42','Seed 52','Seed 62'],error_rows)
    overlap_table=table('tab:scenario-overlap','Exact GeNIS cross-source record overlap in scenarios 3--5',
        ['Pair','Full records','Predictor rows'],
        [[f"{r['left']} / {r['right']}",f"{r['full_records']['shared_rows_multiplicity']:,}",
          f"{r['predictor_patterns']['shared_rows_multiplicity']:,}"] for r in overlap['pairs']])
    return '\n'.join([
        r'\subsection{Audit follow-up and cohort composition}',
        training_table,purge_table,error_table,overlap_table,
        r'Tables~\ref{tab:training-composition} and~\ref{tab:purge-composition} expose the population changed by FlowID purging. '
        r'Benign training counts range from 2 to 155 (0.02--0.12\% of training rows), compared with 10.59\% benign in the full GeNIS release. '
        r'Uniform nested sampling preserves the eligible post-purge pool distribution in expectation, not the unpurged source distribution. '
        r'These are conditional training-size comparisons; they do not establish whether imbalance, source change, or their interaction causes the failures. '
        r'No grouping rule was relaxed and no class-rebalanced refit was substituted for these results.',
        r'Table~\ref{tab:error-coverage} reports error coverage, not a new explanation experiment. '
        r'Every cohort has 100 records but only 0--2 errors; the Gotham multiclass cohorts each explain one error despite hundreds of full-test errors. '
        r'The explanation findings therefore have sparse coverage of model failures and do not validate explanations for all misclassification types.',
        r'GeNIS scenarios 3, 4 and 5 contain 828,896, 828,886 and 828,888 rows. '
        r'We checked their complete CSV records from the hash-verified archive rather than inferring duplication from file sizes. '
        r'Table~\ref{tab:scenario-overlap} counts multiset intersections of SHA-256 fingerprints of field-string arrays ordered by column name. '
        r'Full records include all fields; predictor rows use candidate predictors before fold-local constant filtering, excluding labels and declared metadata. '
        r'Each pair shares 40,259 full records, about 4.9\% of either file, and 40,264--40,268 predictor rows with multiplicity. '
        r'The files are not near-total exact copies under these definitions. Exact string matching does not test numeric-tolerance similarity or establish independent generation. '
        r'These are cross-source overlaps, not measured residual train/test leakage after the declared FlowID purge. '
        r'Shared simulation mechanisms can remain even when exact records differ.',
    ])+'\n'


def revise_source(source,root):
    if EVIDENCE_SNAPSHOT.startswith('SET_'):raise ValueError('Freeze the audit evidence snapshot first')
    tables,_=verify(root)
    def replace(old,new):
        nonlocal source
        if old not in source:raise ValueError('Missing journal revision anchor: '+old[:70])
        source=source.replace(old,new)
    replace('Selection is stratified by true class and prioritizes available misclassification types. '
            'Thus the explanation cohort is intentionally diagnostic and is not a prevalence-representative sample;',
            'Selection starts with true-class stratification. Binary selection covers available true/predicted-class combinations; '
            'multiclass selection adds one error only if errors exist and the initial sample contains none. '
            'Each 100-record cohort contains only 0--2 errors, so this is a selected comparison cohort with sparse error coverage, '
            'not a prevalence-representative or comprehensive failure sample;')
    replace('Explanation sampling prioritizes error types,',
            'Binary explanation sampling covers available true/predicted combinations, whereas multiclass sampling only ensures an error is present when otherwise absent,')
    replace('The pre-specified TreeSHAP-greater directional test is significant',
            'The one-sided TreeSHAP-greater test, whose direction was inherited from earlier CIC/UNSW work rather than prospectively preregistered, is significant')
    replace('Table V summarizes the three model seeds.',
            'Table V summarizes the three model seeds. The 24 contexts represent eight dataset/task/model settings with three seeds each, not 24 independent datasets.')
    replace('Feature reduction results are exploratory seed-42 refits',
            'The All entry is a separate refit with importance-ordered columns, not the primary fitted model. '
            'For Gotham multiclass XGBoost its legacy label-union macro-F1 is 0.8674, versus 0.8659 for the primary fit. '
            'Feature reduction results are exploratory seed-42 refits')
    ratios=[100*r['retained_training_benign']/r['available_training_benign'] for r in tables['purge_by_fold.csv']]
    replace('No source or group overlaps within a fold.',
            'No source or group overlaps within a fold. The purge is class-asymmetric: '
            '99.18--100\\% of removed GeNIS rows are benign, leaving '
            f'{min(ratios):.2f}--{max(ratios):.2f}\\% of available training benign rows '
            r'(Table~\ref{tab:purge-composition}).')
    replace('Capped and uncapped results use different test compositions',
            'In this scenario, the connection-key exclusion removes 6,856 benign records and no attacks. '
            'Capped and uncapped results use different test compositions')
    replace('Increasing the GeNIS training cohort from 10,000 to 160,000 rows improves some scenarios',
            'Within the severely benign-depleted post-purge GeNIS pools, increasing training from 10,000 to 160,000 rows improves some scenarios')
    replace('dc61046',EVIDENCE_SNAPSHOT)
    replace(r'\section{Discussion and threats to validity}',additions(root)+r'\section{Discussion and threats to validity}')
    return source
