"""Independent replications; common seeds across scenarios enable paired comparisons."""
from copy import deepcopy
import pandas as pd
from config import default_config
from simulation import run_simulation
from metrics import calculate_metrics


def default_scenarios():
    base = default_config()
    return {name:{**deepcopy(base), 'computers':pcs, 'session_limit':cap}
            for name,pcs,cap in [('20 computers',20,None),('25 computers',25,None),
                                 ('30 computers',30,None),('20 computers, 45-min cap',20,45)]}


def run_experiments(scenarios, seeds):
    if not scenarios or not seeds:
        raise ValueError('Provide at least one scenario and seed.')
    if len(seeds)!=len(set(seeds)):
        raise ValueError('Replications must use distinct seeds.')
    rows = []
    for name, config in scenarios.items():
        for replication, seed in enumerate(seeds,1):
            run = run_simulation({**deepcopy(config),'seed':seed,'student_limit':None})
            rows.append({'scenario':name,'replication':replication,'seed':seed,**calculate_metrics(run)})
    detail = pd.DataFrame(rows)
    measures = ['students_served','mean_wait','probability_wait','utilization','max_queue',
                'overtime','limited_fraction','unmet_minutes','throughput_per_hour']
    summary = detail.groupby('scenario',sort=False)[measures].agg(['mean','std','min','max'])
    summary.columns = ['_'.join(x) for x in summary.columns]
    return detail,summary.reset_index()
