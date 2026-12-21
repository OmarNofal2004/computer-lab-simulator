"""An explicit next-event FIFO simulation; no simulation framework is used."""
from collections import deque
from copy import deepcopy
import heapq
import random
from config import validate_config
from probability import map_digit, RESOLUTION

MAX_STUDENTS = 100000


def run_simulation(config, digits=None):
    errors = validate_config(config)
    if errors:
        raise ValueError('\n'.join(errors))
    c = deepcopy(config)
    # Separate streams keep arrival and requested-session draws comparable across scenarios.
    arrival_rng = random.Random(c['seed'])
    session_rng = random.Random(c['seed'] ^ 0x5DEECE66D)
    streams = {k: iter(digits.get(k, [])) for k in ['arrival', 'session']} if digits is not None else None
    draws = []

    def sample(kind):
        if streams is not None:
            try:
                digit = next(streams[kind])
            except StopIteration:
                raise ValueError(f'Manual {kind} digits exhausted. Add more digits or reduce the student limit.') from None
        else:
            digit = (arrival_rng if kind == 'arrival' else session_rng).randrange(RESOLUTION)
        value = map_digit(c[f'{kind}_distribution'], digit)
        draws.append({'draw': len(draws)+1, 'stream': kind, 'digit': int(digit), 'value': value})
        return value, int(digit)

    students, arrivals = [], []
    t, stop_reason = 0.0, 'arrival_cutoff'
    while True:
        if c['student_limit'] is not None and len(students) >= c['student_limit']:
            stop_reason = 'student_limit'
            break
        if not students and c['first_arrival'] == 'at_opening':
            gap, ad = 0.0, None
        else:
            gap, ad = sample('arrival')
        t += gap
        if t >= c['day_minutes']:
            break  # Arrivals at the cutoff are not admitted; terminal draw remains in draw_log.
        if len(students) >= MAX_STUDENTS:
            raise ValueError('Run exceeds 100000 students. Increase interarrival times or shorten the day.')
        requested, sd = sample('session')
        actual = min(requested, c['session_limit']) if c['session_limit'] is not None else requested
        sid = len(students)+1
        students.append({'student': sid, 'arrival_digit': ad, 'interarrival': gap, 'arrival': t,
                         'session_digit': sd, 'requested_duration': requested, 'actual_duration': actual})
        arrivals.append((t, 1, sid))

    events = arrivals + [(c['day_minutes'], 2, 0)]
    heapq.heapify(events)
    free = list(range(1,c['computers']+1))
    heapq.heapify(free)
    queue = deque()
    busy = 0
    log = [{'time':0.0,'event':'opening','student':None,'computer':None,'waiting':0,
            'busy':0,'available':c['computers']}]

    def record(time, event, student=None, computer=None):
        log.append({'time':time,'event':event,'student':student,'computer':computer,
                    'waiting':len(queue),'busy':busy,'available':len(free)})

    while events:
        time, priority, sid = heapq.heappop(events)
        if priority == 0:
            pc = students[sid-1]['computer']
            heapq.heappush(free,pc)
            busy -= 1
            record(time,'departure',sid,pc)
        elif priority == 1:
            queue.append(sid)
            record(time,'arrival',sid)
        else:
            record(time,'admissions_closed')
        # Dispatch immediately: older queued students precede simultaneous new arrivals.
        while free and queue:
            next_sid, pc = queue.popleft(), heapq.heappop(free)
            row = students[next_sid-1]
            row.update(computer=pc, start=time, end=time+row['actual_duration'], wait=time-row['arrival'])
            row['time_in_system'] = row['end']-row['arrival']
            busy += 1
            record(time,'session_start',next_sid,pc)
            heapq.heappush(events,(row['end'],0,next_sid))

    return {'config':c, 'mode':'manual' if digits is not None else 'automatic', 'students':students,
            'events':log, 'draw_log':draws, 'stop_reason':stop_reason,
            'manual_digits':deepcopy(digits), 'end_time':log[-1]['time'],
            'rules':{'queue':'FIFO','initial_state':'empty','closing':'stop arrivals, drain all admitted students',
                     'ties':'departures, arrivals in student order, admissions cutoff marker',
                     'computer_choice':'lowest currently available computer ID'}}
