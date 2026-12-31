"""Isolate the early actor-state discrepancy in private BlastEm replays."""

from concurrent.futures import ProcessPoolExecutor
import csv
import itertools
from pathlib import Path
import sys

from run_baselines import genesis, root

sys.path.insert(0, str(root / 'Boogerman_v1_Project/tools'))
from assemble_genesis_h import HOOKS, CAVE
from build_patches import finalize, hashes, verify_identity


PRIVATE = root / 'private'
OUT = PRIVATE / 'actor-drift-audit'
FEATURES = {
    'hud-a': (0x00796,),
    'hud-b': (0x007D6,),
    'critical': (0x0097C,),
    'bonus': (0x00CA2,),
}


def replay(task):
    name, image = task
    output = OUT / name
    genesis('blastem', 'USA', None, False, True, image, output)
    return name


def main():
    OUT.mkdir(exist_ok=True)
    clean = (PRIVATE / 'genesis_usa.md').read_bytes()
    tested = (PRIVATE / 'genesis_usa_h_finalboss_fix.md').read_bytes()
    verify_identity(clean, 'genesis')
    if hashes(tested)['crc32'] != 'E7A6EEBC':
        raise ValueError('Expected the packaged development candidate')
    tasks = [('clean', None), ('clean-repeat', None)]
    for count in range(1, len(FEATURES) + 1):
        for features in itertools.combinations(FEATURES, count):
            name = '+'.join(features)
            diagnostic = bytearray(clean)
            start, stop = CAVE
            diagnostic[start:stop] = tested[start:stop]
            for feature in features:
                for offset in FEATURES[feature]:
                    original, replacement = HOOKS[offset]
                    end = offset + len(original)
                    if clean[offset:end] != original or tested[offset:end] != replacement:
                        raise ValueError(f'Unexpected bytes at {offset:06X}')
                    diagnostic[offset:end] = replacement
            candidate = finalize(diagnostic, 'genesis')
            if features == tuple(FEATURES) and candidate != tested:
                raise ValueError('Feature reconstruction differs from the packaged candidate')
            image = OUT / f'{name}.md'
            image.write_bytes(candidate)
            tasks.append((name, image))
    with ProcessPoolExecutor(max_workers=4) as pool:
        completed = tuple(pool.map(replay, tasks))
    with (OUT / 'clean/frames.csv').open(newline='') as stream:
        expected = list(csv.DictReader(stream))
    print('Compared', len(expected), 'frames per run')
    for name in completed:
        with (OUT / name / 'frames.csv').open(newline='') as stream:
            actual = list(csv.DictReader(stream))
        differences = [(row['frame'], [key for key in row if row[key] != ref[key]])
                       for ref, row in zip(expected, actual, strict=True) if ref != row]
        print('AUDIT', name, len(differences), differences[:8])


if __name__ == '__main__':
    main()
