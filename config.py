"""Configuration defaults are synthetic assumptions, not observed UCAS data."""
from copy import deepcopy
from math import isfinite
from probability import validate_distribution

DEFAULT_CONFIG = {
    'computers': 20, 'day_minutes': 480.0, 'session_limit': None,
    'first_arrival': 'sampled', 'seed': 20261219, 'student_limit': None,
    'arrival_distribution': [{'value': v, 'probability': p} for v, p in [(1,.30),(2,.35),(3,.20),(4,.10),(5,.05)]],
    'session_distribution': [{'value': v, 'probability': p} for v, p in [(20,.10),(30,.20),(45,.35),(60,.25),(90,.10)]],
}


def default_config():
    return deepcopy(DEFAULT_CONFIG)


def validate_config(config):
    errors = []
    if not isinstance(config, dict):
        return ['Configuration must be a JSON object.']
    for key, lower, upper in [('computers',1,200), ('seed',0,2**32-1)]:
        v = config.get(key)
        if not isinstance(v, int) or isinstance(v, bool) or not lower <= v <= upper:
            errors.append(f'{key} must be an integer from {lower} to {upper}.')
    for key, optional in [('day_minutes',False),('session_limit',True)]:
        v = config.get(key)
        if v is None and optional:
            continue
        if not isinstance(v,(int,float)) or isinstance(v,bool) or not isfinite(v) or v <= 0 or v > 100000:
            errors.append(f'{key} must be a positive finite number up to 100000.')
    if config.get('first_arrival') not in ['sampled','at_opening']:
        errors.append('first_arrival must be sampled or at_opening.')
    n = config.get('student_limit')
    if n is not None and (not isinstance(n,int) or isinstance(n,bool) or not 1 <= n <= 100000):
        errors.append('student_limit must be empty or an integer from 1 to 100000.')
    errors.extend(validate_distribution(config.get('arrival_distribution'), 'Interarrival table', True))
    errors.extend(validate_distribution(config.get('session_distribution'), 'Session table'))
    return errors
