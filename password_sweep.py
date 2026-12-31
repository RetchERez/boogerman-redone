"""Check known password entries independently on each Healthbar Only build."""

import argparse
from concurrent.futures import ProcessPoolExecutor
import csv
from pathlib import Path
import re

from genesis_password import run as run_genesis
from run_baselines import snes, mesen


ROOT = Path(__file__).resolve().parent
ICONS = 'BM ASM SC FG MG PC RG TR OG NG'.split()


def genesis_trial(task):
    target, stage, level, symbols, rom, entry_hp = task
    tag = re.sub(r'[^a-z0-9]+', '-', stage.lower())
    captures = run_genesis(target, 'genesis_plus_gx', symbols, None, False, False, tag, rom)
    _, observed, hp = captures[-1]
    return stage, level, observed, hp, 'MATCH' if (level, entry_hp) == (observed, hp) else 'REVIEW'


def snes_trial(task):
    stage, steps, rom, meter_output, entry_hp, native_capes, heart_meter, score_hearts, region = task
    tag = re.sub(r'[^a-z0-9]+', '-', stage.lower())
    if meter_output:
        location = snes(False, 'y', tag, False, False, mesen, False, rom, False, steps,
                        output=meter_output / tag, region=region)
        lines = (location / 'stdout.log').read_text(encoding='utf-8').splitlines()
        if native_capes:
            observed = [line.split(',')[2:] for line in lines if line.startswith('TOP_HUD_NATIVE_CAPES,')]
            if len(observed) == 1:
                hp, digest, color = observed[0]
                red = int(color, 16)
                if int(hp) == entry_hp and digest == '39AA0037' and (red & 31) > 20 and red >> 5 == 0:
                    return stage, tag, 'METER_PRESENT'
            return stage, tag, 'REVIEW'
        prefix = 'SCORE_HUD_CELLS,' if score_hearts else 'TOP_HUD_CELLS,'
        cells = [line.split(',') for line in lines if line.startswith(prefix)]
        expected = {
            2: ['0002', '0000', '3C75', '3C77', '3C77', '3C78', '0000'],
            4: ['0004', '3C75', '3C77', '3C77', '3C77', '3C77', '3C78'],
        }[entry_hp]
        if heart_meter:
            expected = ['2477' if cell == '3C77' else cell for cell in expected]
        if score_hearts:
            expected = [expected[0], f'{(entry_hp << 10) | 0x75:04X}',
                        *('2477' if cell == '3C77' else cell for cell in expected[2:])]
        if len(cells) != 1 or cells[0][2:] != expected:
            return stage, tag, 'REVIEW'
        return stage, tag, 'METER_PRESENT'
    snes(False, 'y', tag, False, False, mesen, False, rom, False, steps, region=region)
    return stage, tag, 'CAPTURED'


def sweep(region, rom, meter_output=None, entry_hp=2, tag=None, native_capes=False, heart_meter=False,
          workers=4, score_hearts=False):
    path = ROOT / 'Boogerman_v1_Project/reference/stage_access.csv'
    with path.open(newline='', encoding='utf-8') as stream:
        source = list(csv.DictReader(stream))
    if region in ('SNES', 'SNES-Europe'):
        entries = []
        for row in source:
            if row['platform'] != 'SNES':
                continue
            stage, secret = row['stage'], row['published_password'].split()
            if len(secret) != 3 or any(icon not in ICONS for icon in secret):
                raise ValueError(f'Unresolved SNES password for {stage}')
            entries.append((stage, tuple(ICONS.index(icon) for icon in secret), rom, meter_output, entry_hp,
                            native_capes, heart_meter, score_hearts, 'Europe' if region == 'SNES-Europe' else 'USA'))
        columns = ('stage', 'capture', 'result')
        trial = snes_trial
    else:
        entries = []
        for row in source:
            if row['platform'] != 'Genesis':
                continue
            stage, secret = row['stage'], row['published_password']
            symbols = (3, 9, 3, 5) if stage == 'Hickboy' else tuple((-int(digit)) % 10 for digit in secret)
            entries.append((region, stage, int(row['recomp_candidate_level_id']), symbols, rom, entry_hp))
        columns = ('stage', 'expected_level', 'observed_level', 'entry_hp', 'result')
        trial = genesis_trial
    suffix = tag or ('H' if rom else 'clean')
    report = meter_output / 'top_meter_stage_entries.csv' if meter_output else ROOT / 'private' / f'password_sweep_{region.lower()}_{suffix}.csv'
    report.parent.mkdir(parents=True, exist_ok=True)
    with report.open('w', newline='', encoding='utf-8') as stream, ProcessPoolExecutor(max_workers=workers) as pool:
        writer = csv.writer(stream)
        writer.writerow(columns)
        for result in pool.map(trial, entries):
            writer.writerow(result)
            stream.flush()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('region', choices=('USA', 'Europe', 'SNES', 'SNES-Europe'))
    parser.add_argument('--candidate', type=Path)
    parser.add_argument('--meter-output', type=Path, help='Verify and save the SNES top-meter sweep privately')
    parser.add_argument('--entry-hp', type=int, choices=(2, 4), default=2)
    art = parser.add_mutually_exclusive_group()
    art.add_argument('--native-capes', action='store_true')
    art.add_argument('--heart-meter', action='store_true')
    art.add_argument('--score-hearts', action='store_true', help='Check heart cells in the native score transfer')
    parser.add_argument('--workers', type=int, choices=range(1, 5), default=4)
    parser.add_argument('--tag', choices=('boot-sat-h', 'boot-sat-hr', 'hud-v1-cape'))
    args = parser.parse_args()
    if args.meter_output and (args.region not in ('SNES', 'SNES-Europe') or not args.candidate):
        parser.error('--meter-output requires a labeled SNES candidate')
    if (args.native_capes or args.heart_meter or args.score_hearts) and not args.meter_output:
        parser.error('Meter art checks require --meter-output')
    sweep(args.region, args.candidate, args.meter_output, args.entry_hp, args.tag,
          args.native_capes, args.heart_meter, args.workers, args.score_hearts)
