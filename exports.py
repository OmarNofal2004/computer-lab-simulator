"""Portable exports contain the settings and draws needed to reproduce a run."""
import io
import json
import zipfile
import pandas as pd
from metrics import calculate_metrics,per_computer


def csv_bytes(rows):
    return pd.DataFrame(rows).to_csv(index=False).encode('utf-8-sig')


def run_zip(run):
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer,'w',zipfile.ZIP_DEFLATED) as z:
        for name,rows in [('students',run['students']),('events',run['events']),
                          ('random_draws',run['draw_log']),('computers',per_computer(run)),
                          ('summary',[calculate_metrics(run)])]:
            z.writestr(name+'.csv',csv_bytes(rows))
        z.writestr('run.json',json.dumps(run,indent=2))
    return buffer.getvalue()


def experiments_zip(detail,summary,scenarios,seeds):
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer,'w',zipfile.ZIP_DEFLATED) as z:
        z.writestr('replications.csv',detail.to_csv(index=False))
        z.writestr('scenario_summary.csv',summary.to_csv(index=False))
        z.writestr('experiment_config.json',json.dumps({'scenarios':scenarios,'seeds':seeds},indent=2))
    return buffer.getvalue()
