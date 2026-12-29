"""Describe observed warm-call selection sensitivity for three-call sweeps."""
import argparse
import csv
import math
from statistics import geometric_mean, mean


def summarize(rows, candidate, baseline='stock'):
    if not candidate or not baseline or candidate == baseline:
        raise ValueError('choose two distinct modes')
    groups = {}
    for row in rows:
        mode = row['mode']
        if mode not in (baseline, candidate):
            continue
        model = row.get('model', 'single-model')
        session = row.get('session', 'unspecified')
        tokens, call = int(row['tokens']), int(row['call'])
        ms = float(row['total_ms'])
        if not session or not model or tokens <= 0 or not math.isfinite(ms) or ms <= 0:
            raise ValueError('invalid model, length or timing')
        if call not in (1, 2, 3) or row['in_warm_mean'] != ('0' if call == 1 else '1'):
            raise ValueError('expected cold call 1 and warm calls 2 and 3')
        calls = groups.setdefault((session, model), {}).setdefault(tokens, {}).setdefault(mode, {})
        if call in calls:
            raise ValueError(f'duplicate {session} {model} {tokens} {mode} call {call}')
        calls[call] = ms
    if not groups:
        raise ValueError('no rows for selected modes')

    results = {}
    for (session, model), lengths in sorted(groups.items()):
        ratios = []
        for tokens, modes in sorted(lengths.items()):
            if len(modes) != 2 or any(len(calls) != 3 for calls in modes.values()):
                raise ValueError(f'incomplete pair at {session} {model} {tokens}')
            stock, trial = ([modes[m][i] for i in (2, 3)] for m in (baseline, candidate))
            matched = [a / b for a, b in zip(stock, trial)]
            # Positive ratios make each geometric mean monotone in every length.
            ratios.append((mean(stock) / mean(trial), min(matched), max(matched),
                           min(stock) / max(trial), max(stock) / min(trial)))
        results[session, model] = sorted(lengths), tuple(map(geometric_mean, zip(*ratios)))
    return results


def _checked_rows(source):
    reader = csv.DictReader(source, strict=True)
    fields = reader.fieldnames or []
    # DictReader keeps only the last value of a repeated key, even for session.
    if len(set(fields)) != len(fields):
        raise ValueError('duplicate CSV column name')
    for row in reader:
        if None in row or None in row.values():
            raise ValueError(f'field count differs from header at line {reader.line_num}')
        yield row


def read_csv(path, candidate, baseline):
    with open(path, newline='', encoding='utf-8-sig') as source:
        return summarize(_checked_rows(source), candidate, baseline)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('csv_file')
    parser.add_argument('candidate')
    parser.add_argument('--baseline', default='stock')
    args = parser.parse_args()
    try:
        results = read_csv(args.csv_file, args.candidate, args.baseline)
    except (KeyError, ValueError, TypeError, OSError, csv.Error) as error:
        parser.error(str(error))
    print('Within-process selection ranges only (no confidence intervals)')
    for (session, model), (lengths, values) in results.items():
        ref, lo, hi, low, high = values
        print(f'{session} {model} {lengths}  warm means {ref:.6f}x  '
              f'matched [{lo:.6f}, {hi:.6f}]  independent [{low:.6f}, {high:.6f}]')


if __name__ == '__main__':
    main()
