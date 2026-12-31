"""Run private SNES pickup checks starting from original password entries."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
import os
from pathlib import Path

from password_sweep import ICONS
from run_baselines import mesen, root, snes


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('image', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('stages', nargs='+')
    parser.add_argument('--region', choices=('USA', 'Europe'), default='USA')
    parser.add_argument('--assist-position', action='store_true')
    parser.add_argument('--showcase', action='store_true', help='Move the test pickup clear of the foreground')
    parser.add_argument('--start-hp', type=int, choices=range(1, 6), help='Seed the health comparison at contact')
    args = parser.parse_args()
    if (args.showcase or args.start_hp) and not args.assist_position:
        parser.error('Showcase and health fixtures require --assist-position')
    table = root / 'Boogerman_v1_Project/reference/stage_access.csv'
    with table.open(newline='', encoding='utf-8') as stream:
        passwords = {row['stage']: tuple(ICONS.index(icon) for icon in row['published_password'].split())
                     for row in csv.DictReader(stream) if row['platform'] == 'SNES'}
    os.environ['REDONE_HEART_PICKUP_TRIAL'] = '1'
    if args.assist_position:
        os.environ['REDONE_HEART_PICKUP_ASSIST'] = '1'
    if args.showcase:
        os.environ['REDONE_HEART_PICKUP_SHOWCASE'] = '1'
    if args.start_hp:
        os.environ['REDONE_HEART_PICKUP_START_HP'] = str(args.start_hp)

    def check(stage):
        tag = stage.lower().replace(' ', '-')
        folder = snes(False, 'y', tag, False, False, mesen, False, args.image,
                      password_steps=passwords[stage], output=args.output / tag, region=args.region)
        lines = (folder / 'stdout.log').read_text(encoding='utf-8').splitlines()
        return stage, [line for line in lines if line.startswith('HEALTH_PICKUP_')]

    with ThreadPoolExecutor(max_workers=4) as pool:
        for stage, evidence in pool.map(check, args.stages):
            print(stage, evidence, flush=True)


if __name__ == '__main__':
    main()
