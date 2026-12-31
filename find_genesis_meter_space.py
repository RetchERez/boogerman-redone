"""Locate unused-looking pattern ranges in existing private VRAM snapshots."""

from collections import defaultdict
from pathlib import Path


root = Path(__file__).resolve().parent / 'private'
zero = 2166136261
for _ in range(32):
    zero = (zero * 16777619) & 0xFFFFFFFF

captures = []
for region in ('USA', 'Europe'):
    by_frame = defaultdict(set)
    with (root / f'clean-{region}-hud-audit.log').open() as stream:
        for row in stream:
            if row.startswith('VRAM_TILE,'):
                _, frame, index, digest = row.strip().split(',')
                if int(digest, 16) == zero:
                    by_frame[int(frame)].add(int(index, 16))
    captures.extend(by_frame.values())

candidates = sorted(set.intersection(*captures))
runs = []
for tile in candidates:
    if runs and tile == runs[-1][-1] + 1:
        runs[-1].append(tile)
    else:
        runs.append([tile])
for run in runs:
    if len(run) >= 5:
        print(f'{run[0]:03X}-{run[-1]:03X} ({len(run)} patterns)',
              f'VRAM {32 * run[0]:04X}-{32 * (run[-1] + 1) - 1:04X}')
