"""Rebuild all numerical results and figures: python run_experiments.py."""
from pathlib import Path
import json
import random
import pandas as pd
from config import default_config
from simulation import run_simulation
from experiments import default_scenarios,run_experiments
from metrics import calculate_metrics
from probability import map_digit,expected_value,assignment_table
from exports import run_zip,experiments_zip
from tests.test_simulation import manual_case


def main(skip_charts=False):
    out=Path(__file__).resolve().parent/'results'
    out.mkdir(exist_ok=True)
    scenarios=default_scenarios(); seeds=list(range(1000,1030))
    detail,summary=run_experiments(scenarios,seeds)
    detail.to_csv(out/'replications.csv',index=False)
    summary.to_csv(out/'scenario_summary.csv',index=False)
    (out/'experiment_config.json').write_text(json.dumps({'scenarios':scenarios,'seeds':seeds},indent=2),encoding='utf-8')
    (out/'experiments.zip').write_bytes(experiments_zip(detail,summary,scenarios,seeds))
    run=run_simulation(default_config())
    (out/'baseline_run.zip').write_bytes(run_zip(run))
    (out/'baseline_run.json').write_text(json.dumps(run,indent=2),encoding='utf-8')
    pd.DataFrame(run['students']).to_csv(out/'baseline_students.csv',index=False)
    pd.DataFrame([calculate_metrics(run)]).to_csv(out/'baseline_summary.csv',index=False)
    c,d=manual_case(); manual=run_simulation(c,d)
    (out/'manual_verification.zip').write_bytes(run_zip(manual))
    pd.DataFrame(manual['students']).to_csv(out/'manual_actual.csv',index=False)
    expected=pd.DataFrame([(1,0,1,0,5,0),(2,1,2,1,4,0),(3,2,2,4,7,2),(4,3,1,5,10,2),(5,5,2,7,10,2)],
                          columns=['student','arrival','computer','start','end','wait'])
    expected.to_csv(out/'manual_expected.csv',index=False)
    checks=[]
    for kind in ['arrival','session']:
        table=default_config()[kind+'_distribution']; n=50000; rng=random.Random(173)
        sample=[map_digit(table,rng.randrange(10000)) for _ in range(n)]
        expected_mean=expected_value(table)
        se=(sum(r['probability']*(r['value']-expected_mean)**2 for r in table)/n)**.5
        checks.append({'input':kind,'draws':n,'seed':173,'expected_mean':expected_mean,
                       'sample_mean':sum(sample)/n,'standard_error':se,'within_5_se':abs(sum(sample)/n-expected_mean)<5*se})
        pd.DataFrame(assignment_table(table)).to_csv(out/(kind+'_probabilities.csv'),index=False)
    pd.DataFrame(checks).to_csv(out/'input_mean_checks.csv',index=False)
    if not skip_charts:
        import matplotlib.pyplot as plt
        from charts import waiting_chart,occupancy_chart,comparison_chart
        for name,fig in [('waiting_times',waiting_chart(run)),('occupancy',occupancy_chart(run)),
                         ('scenario_comparison',comparison_chart(summary))]:
            fig.savefig(out/(name+'.png'),dpi=160); plt.close(fig)
    print(summary[['scenario','mean_wait_mean','mean_wait_std','utilization_mean','limited_fraction_mean']].to_string(index=False))
    print('Results saved in',out)


if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--skip-charts',action='store_true',help='Export numerical results without loading Matplotlib.')
    main(parser.parse_args().skip_charts)
