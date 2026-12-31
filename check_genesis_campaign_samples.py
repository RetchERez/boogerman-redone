"""Summarize private input-only campaign telemetry without exporting the movie."""

import argparse
import csv
from pathlib import Path


FIELDS = ('level', 'hp', 'tries', 'recovery', 'mucus', 'gas', 'plungers')
ROOT = Path(__file__).resolve().parent / 'private/campaign-inputs'


def read(name):
    with (ROOT / name).open(newline='') as stream:
        return list(csv.DictReader(stream))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('target', help='Candidate telemetry file under private/campaign-inputs')
    parser.add_argument('--minimum', type=int, default=1)
    parser.add_argument('--ignore-hp', action='store_true')
    args = parser.parse_args()
    stock = read('gens11b-1A7A2BEC-77500-retry.csv')
    trial = read(args.target)
    fields = tuple(field for field in FIELDS if not args.ignore_hp or field != 'hp')
    observed = {}
    for a, b in zip(stock, trial, strict=True):
        if a['frame'] != b['frame']:
            raise ValueError('Frame alignment differs in the given files')
        if int(a['frame']) < args.minimum:
            continue
        for field in fields:
            if a[field] != b[field] and field not in observed:
                observed[field] = (a['frame'], a[field], b[field], a['game_tick'], b['game_tick'])
    for key in fields:
        print(key, observed.get(key, 'match'))


if __name__ == '__main__':
    main()
