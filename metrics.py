"""Student measures cover all admitted students; time averages cover [0, cutoff]."""
from statistics import mean
from probability import expected_value


def calculate_metrics(run):
    rows, c = run['students'], run['config']
    day = c['day_minutes']
    avg = lambda xs: mean(xs) if xs else 0.0
    busy_area, queue_area, max_queue = 0.0, 0.0, 0
    for left,right in zip(run['events'],run['events'][1:]):
        width = max(0.0,min(right['time'],day)-min(left['time'],day))
        busy_area += width*left['busy']
        queue_area += width*left['waiting']
        if width > 0:
            max_queue = max(max_queue,left['waiting'])
    waits = [r['wait'] for r in rows]
    waiting = [x for x in waits if x > 0]
    utilization = busy_area/(day*c['computers'])
    result = {
        'students_served':len(rows),'completed_by_close':sum(r['end']<=day for r in rows),
        'mean_wait':avg(waits),'max_wait':max(waits,default=0.0),
        'probability_wait':len(waiting)/len(rows) if rows else 0.0,
        'mean_wait_if_waiting':avg(waiting),'mean_time_in_system':avg([r['time_in_system'] for r in rows]),
        'utilization':utilization,'idle_fraction':1-utilization,'mean_queue':queue_area/day,
        'max_queue':max_queue,'overtime':max(0.0,run['end_time']-day),
        'throughput_per_hour':sum(r['end']<=day for r in rows)/(day/60),
        'limited_fraction':sum(r['actual_duration']<r['requested_duration'] for r in rows)/len(rows) if rows else 0.0,
        'unmet_minutes':sum(r['requested_duration']-r['actual_duration'] for r in rows),
        'mean_requested_duration':avg([r['requested_duration'] for r in rows]),
        'mean_actual_duration':avg([r['actual_duration'] for r in rows]),
        'expected_interarrival':expected_value(c['arrival_distribution']),
        'expected_requested_duration':expected_value(c['session_distribution']),
    }
    for kind in ['arrival','session']:
        values = [d['value'] for d in run['draw_log'] if d['stream']==kind]
        result[f'sample_mean_{kind}'] = avg(values) if values else None
        result[f'draw_count_{kind}'] = len(values)
    return result


def per_computer(run):
    day = run['config']['day_minutes']
    return [{'computer':pc,
             'students_served':sum(r['computer']==pc for r in run['students']),
             'utilization':sum(max(0,min(r['end'],day)-min(r['start'],day))
                               for r in run['students'] if r['computer']==pc)/day}
            for pc in range(1,run['config']['computers']+1)]
