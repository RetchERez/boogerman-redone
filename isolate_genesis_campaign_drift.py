"""Replay disjoint labeled Genesis HUD edits to localize gameplay divergence."""

from concurrent.futures import ThreadPoolExecutor
import csv
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / 'Boogerman_v1_Project/tools'))
from assemble_genesis_h import HOOKS, LABELED_CAVE, METER_LOADER
from build_patches import finalize, hashes, verify_identity


def replay(task):
    name, image = task
    frames = 9000
    result = subprocess.run([sys.executable, str(ROOT / 'replay_gens11b.py'), '--frames', str(frames),
                             '--candidate', str(image)], check=True, capture_output=True, text=True)
    crc = hashes(image.read_bytes())['crc32']
    capture = ROOT / 'private/campaign-inputs' / f'gens11b-{crc}-{frames}.csv'
    with capture.open(newline='') as stream:
        entries = list(csv.DictReader(stream))
    return name, entries, result.stdout.strip()


def main():
    private = ROOT / 'private'
    clean = (private / 'genesis_usa.md').read_bytes()
    verify_identity(clean, 'genesis')
    labeled = (private / 'genesis-cape-meter/usa.md').read_bytes()
    if hashes(labeled)['crc32'] != 'EC3EBFF7':
        raise ValueError('Expected exact tested labeled HUD')
    loader, native = METER_LOADER['genesis']
    groups = {f'{at:06X}': (at, old) for at, (old, _) in HOOKS.items()}
    groups['loader'] = (loader, native)
    output = private / 'gens-campaign-isolation'
    output.mkdir(exist_ok=True)
    plans = {'all': tuple(groups), 'cave-only': (), 'loader-only': ('loader',),
             'renderer-a': ('000796',), 'renderer-b': ('0007D6',),
             'renderers': ('000796', '0007D6'), 'palette': ('00097C', '000CA2')}
    plans.update({f'without-{skip}': tuple(group for group in groups if group != skip) for skip in groups})
    tasks = [('clean', private / 'genesis_usa.md'), ('prior-H', private / 'genesis_usa_h_finalboss_fix.md')]
    for name, enabled in plans.items():
        changed = bytearray(clean)
        start, end = LABELED_CAVE
        changed[start:end] = labeled[start:end]
        for group in enabled:
            offset, old = groups[group]
            span = slice(offset, offset + len(old))
            if clean[span] != old:
                raise ValueError(f'Unexpected original hook at {offset:06X}')
            changed[span] = labeled[span]
        image = output / f'{name}.md'
        target = finalize(changed, 'genesis')
        if name == 'all' and target != labeled:
            raise ValueError('Probe no longer reconstructs exact H')
        image.write_bytes(target)
        tasks.append((name, image))
    with ThreadPoolExecutor(max_workers=4) as pool:
        baseline, *runs = pool.map(replay, tasks)
    for name, entries, summary in runs:
        first = next(((a['frame'], [key for key in a if a[key] != b[key]])
                      for a, b in zip(baseline[1], entries, strict=True) if a != b), None)
        print(name, first, summary)


if __name__ == '__main__':
    main()
