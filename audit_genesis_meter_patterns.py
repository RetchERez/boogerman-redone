"""Check the proposed Genesis VRAM reserve across both password-entry sweeps."""

from concurrent.futures import ThreadPoolExecutor
import argparse
import csv
import os
from pathlib import Path
import re
import subprocess
import sys


root = Path(__file__).resolve().parent
sys.path.insert(0, str(root / 'Boogerman_v1_Project/tools'))
from heart_pickup_tiles import encode_pickup

output = root / 'private/genesis-meter-ownership'
output.mkdir(parents=True, exist_ok=True)
core = root / 'genesis-plus-gx-trace/genesis_plus_gx_libretro.so'


def check(task):
    region, stage, password, expected, labeled, pattern_hashes, grouped, heart_build = task
    name = re.sub(r'[^a-z0-9]+', '-', stage.lower())
    keys = (3, 9, 3, 5) if stage == 'Hickboy' else tuple((-int(digit)) % 10 for digit in password)
    # Run a separate process for each loaded core. Use local exact verified cartridges.
    script = ('import sys; from pathlib import Path; from genesis_password import run; '
              'events = run(sys.argv[1], "genesis_plus_gx", tuple(map(int, sys.argv[2:6])), '
              'Path(sys.argv[6]), False, False, sys.argv[7], Path(sys.argv[8]) if sys.argv[8] else None); '
              'print("FINAL", *events[-1])')
    flag = 'REDONE_LABELED_AUDIT' if labeled else 'REDONE_METER_AUDIT'
    env = {**os.environ, flag: '1'}
    audit = f'grouped-{grouped}' if grouped else 'labeled' if labeled else 'ownership'
    log = output / f'{audit}-{region}-{name}.log'
    image = root / 'private/genesis-cape-meter' / f'{region.lower()}.md' if labeled else None
    hp = 4 if grouped == 'HR' else 2
    if grouped:
        del env[flag]
        env['REDONE_GROUPED_AUDIT'] = str(hp)
        revision = 'genesis' if region == 'USA' else 'genesis-europe'
        image = root / 'private/cape-meter-grouped-sat-probe' / revision / f'{grouped}.md'
    if heart_build:
        audit = 'heart-pickup'
        log = output / f'{audit}-{region}-{name}.log'
        env = {**os.environ, 'REDONE_HEART_PICKUP_AUDIT': '1'}
        revision = 'genesis' if region == 'USA' else 'genesis-europe'
        image = heart_build / revision / 'HR.md'
        hp = 4
    args = [sys.executable, '-c', script, region, *map(str, keys), str(core), f'meter-audit-{name}',
            str(image) if image else '']
    with log.open('w', encoding='utf-8') as stream:
        subprocess.run(args, cwd=root, env=env, stdout=stream, stderr=subprocess.STDOUT,
                       timeout=30, check=True)
    text = log.read_text(encoding='utf-8')
    found = re.search(r'^FINAL \d+ (\d+) (\d+)$', text, re.MULTILINE)
    if not found or tuple(map(int, found.groups())) != (expected, hp):
        raise ValueError(f'Unexpected {region} {stage} destination')
    if heart_build:
        proof = re.search(r'^HEART_PICKUP_PATTERNS,\d+,(\d+),([0-9A-F]+)$', text, re.MULTILINE)
        return region, stage, bool(proof and (int(proof[1]), int(proof[2], 16)) == (expected, pattern_hashes[0]))
    if labeled:
        present = re.search(r'^LABELED_METER_PRESENT,\d+,(\d+)$', text, re.MULTILINE)
        loaded = [int(digest, 16) for digest in re.findall(r'^LABELED_METER_PATTERN,\d+,([0-9A-F]+)$', text, re.MULTILINE)]
        return region, stage, bool(present and int(present[1]) == expected and loaded == pattern_hashes)
    return {int(tile, 16) for tile in re.findall(r'^METER_TILE_USED,\d+,\d+,([0-9A-F]+)$', text, re.MULTILINE)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--labeled', action='store_true', help='Verify the visible meter and original art for each entry')
    parser.add_argument('--grouped', choices=('H', 'HR'), help='Select a private paired-sprite fixture')
    parser.add_argument('--heart-pickup', type=Path, metavar='BUILD', help='Verify heart pickup patterns in a private build directory')
    args = parser.parse_args()
    args.labeled |= bool(args.grouped)
    pattern_hashes = []
    if args.heart_pickup:
        digest = 2166136261
        for byte in encode_pickup('genesis'):
            digest = ((digest ^ byte) * 16777619) & 0xFFFFFFFF
        pattern_hashes = [digest]
    elif args.labeled:
        art = (root / 'private/genesis-cape-meter/genesis_hp_meter.4bpp').read_bytes()
        if args.grouped:
            art = b''.join(art[index * 32:(index + 1) * 32] for index in (0, 2, 2, 1, 1, 3, 2, 3, 2, 4))
        for start in range(0, len(art), 32):
            hash = 2166136261
            for byte in art[start:start + 32]:
                hash = ((hash ^ byte) * 16777619) & 0xFFFFFFFF
            pattern_hashes.append(hash)
    with (root / 'Boogerman_v1_Project/reference/stage_access.csv').open(newline='', encoding='utf-8') as stream:
        entries = [row for row in csv.DictReader(stream) if row['platform'] == 'Genesis']
    tasks = [(region, row['stage'], row['published_password'], int(row['recomp_candidate_level_id']),
              args.labeled, pattern_hashes, args.grouped, args.heart_pickup.resolve() if args.heart_pickup else None)
             for region in ('USA', 'Europe') for row in entries]
    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(check, tasks))
    if args.labeled or args.heart_pickup:
        failures = [(region, stage) for region, stage, passed in results if not passed]
        kind = 'heart pickup patterns' if args.heart_pickup else 'meter and glyphs'
        print(f'Verified {kind} at {len(results) - len(failures)} of {len(results)} entries')
        print('Unverified entries:', failures)
        if failures:
            raise ValueError(f'Some {kind} need a review')
        return
    used = set().union(*results)
    free = [tile for tile in range(0x5A8, 0x600) if tile not in used]
    print('Verified entries:', len(tasks))
    print('Observed nonzero:', ', '.join(f'{tile:03X}' for tile in sorted(used)))
    print('Observed blank throughout:', ', '.join(f'{tile:03X}' for tile in free))


if __name__ == '__main__':
    main()
