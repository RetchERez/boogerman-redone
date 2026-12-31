"""Independently verify private candidate BPS routes before runtime sign-off."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory


PROJECT = Path(__file__).resolve().parent / 'Boogerman_v1_Project'
sys.path.insert(0, str(PROJECT / 'tools'))
from build_patches import HUD_ROUTES, ROUTES, GuardError, bps_apply, hashes, verify_identity


REVISIONS = {
    'genesis': ('Genesis', '.md', 'genesis-europe'),
    'genesis-europe': ('Genesis Europe', '.md', 'genesis'),
    'snes': ('SNES', '.sfc', 'snes-europe'),
    'snes-europe': ('SNES Europe', '.sfc', 'snes'),
}


def check(build, flips, platform, source, target):
    label, extension, other = REVISIONS[platform]
    folder = build / platform
    base = folder / f'{source}{extension}'
    wrong_region = build / other / f'{source}{extension}'
    expected = (folder / f'{target}{extension}').read_bytes()
    patch = folder / f'{source}-to-{target}.bps'
    source_data = base.read_bytes()
    assert bps_apply(source_data, patch.read_bytes()) == expected, patch.name
    with TemporaryDirectory() as temp:
        scratch = Path(temp)
        output = scratch / ('result' + extension)
        subprocess.run([flips, '--apply', '--exact', patch, base, output], check=True, capture_output=True)
        assert output.read_bytes() == expected, patch.name
        output.unlink()

        corrupted = bytearray(source_data)
        corrupted[-1] ^= 1
        variants = {'corrupted': corrupted, 'copier-prefix': bytes(512) + source_data}
        if source != 'clean':
            variants['wrong-state'] = (folder / f'clean{extension}').read_bytes()
        for kind, data in variants.items():
            (scratch / (kind + extension)).write_bytes(data)
        for invalid in (wrong_region, *(scratch / (kind + extension) for kind in variants)):
            try:
                bps_apply(invalid.read_bytes(), patch.read_bytes())
            except GuardError:
                pass
            else:
                raise RuntimeError(f'Python accepted {invalid.stem} for {platform}/{patch.name}')
            rejected = subprocess.run([flips, '--apply', '--exact', patch, invalid, output], capture_output=True)
            if rejected.returncode == 0 or output.exists():
                raise RuntimeError(f'Flips accepted {invalid.stem} for {platform}/{patch.name}')

    identity = hashes(expected)
    return (label, source, target, 'PASS_CANDIDATE', hashes(source_data)['crc32'],
            identity['crc32'], 'Floating IPS v198 --exact', identity['sha256'])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('candidate', type=Path)
    parser.add_argument('flips', type=Path)
    parser.add_argument('matrix', type=Path)
    parser.add_argument('--hud-release', action='store_true',
                        help='Verify only the three routes in the HUD-only release')
    args = parser.parse_args()
    for platform, (_, extension, _) in REVISIONS.items():
        verify_identity((args.candidate / platform / f'clean{extension}').read_bytes(), platform)
    routes = HUD_ROUTES if args.hud_release else ROUTES
    tasks = [(platform, source, target) for platform in REVISIONS for source, target, _ in routes]
    with ThreadPoolExecutor(max_workers=4) as pool:
        rows = list(pool.map(lambda task: check(args.candidate, args.flips, *task), tasks))
    with args.matrix.open('w', newline='', encoding='utf-8') as stream:
        writer = csv.writer(stream, lineterminator='\n')
        writer.writerow(('platform', 'from', 'to', 'status', 'source_crc32', 'target_crc32',
                         'independent_patcher', 'target_sha256'))
        writer.writerows(rows)
    print(f'{len(rows)} candidate routes passed exact replay and wrong-source rejection')


if __name__ == '__main__':
    main()
