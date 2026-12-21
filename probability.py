"""Discrete PMFs mapped exactly to four-digit integers 0000..9999."""
from math import isfinite, isclose
from numbers import Real, Integral

RESOLUTION = 10000


def validate_distribution(table, name, allow_zero=False):
    errors = []
    if not isinstance(table, list) or not table:
        return [f"{name}: provide at least one value/probability row."]
    total, seen = 0.0, set()
    for row in table:
        if not isinstance(row, dict):
            errors.append(f"{name}: each row must contain value and probability.")
            continue
        v, p = row.get('value'), row.get('probability')
        valid_v = isinstance(v, Real) and not isinstance(v, bool) and isfinite(v)
        if not valid_v or v < 0 or (not allow_zero and v == 0):
            errors.append(f"{name}: durations must be finite and {'nonnegative' if allow_zero else 'positive'}.")
        elif v in seen:
            errors.append(f"{name}: duplicate duration {v}.")
        else:
            seen.add(v)
        if not isinstance(p, Real) or isinstance(p, bool) or not isfinite(p) or not 0 <= p <= 1:
            errors.append(f"{name}: probabilities must be finite numbers between 0 and 1.")
        else:
            total += p
            if not isclose(p * RESOLUTION, round(p * RESOLUTION), abs_tol=1e-7, rel_tol=0):
                errors.append(f"{name}: use at most four decimal places for probabilities.")
    if not isclose(total, 1.0, abs_tol=1e-9, rel_tol=0):
        errors.append(f"{name}: probabilities must sum to 1 (currently {total:g}).")
    if allow_zero and not errors and expected_value(table) <= 0:
        errors.append(f"{name}: mean interarrival time must be positive.")
    return errors


def assignment_table(table):
    result, start = [], 0
    for row in table:
        count = round(row['probability'] * RESOLUTION)
        result.append({**row, 'cumulative_probability': (start + count) / RESOLUTION,
                       'digit_range': f'{start:04d}-{start + count - 1:04d}' if count else 'No digits (p=0)'})
        start += count
    return result


def map_digit(table, digit):
    if not isinstance(digit, Integral) or isinstance(digit, bool) or not 0 <= digit < RESOLUTION:
        raise ValueError('Random digits must be integers from 0000 to 9999.')
    end = 0
    for row in table:
        end += round(row['probability'] * RESOLUTION)
        if digit < end:
            return float(row['value'])
    raise ValueError('The probability table does not cover the digit range.')


def expected_value(table):
    return sum(r['value'] * r['probability'] for r in table)
