"""Check disjoint H/V/full-heal probe routes on private exact cartridge images."""

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / 'Boogerman_v1_Project/tools'))
from build_patches import (GuardError, ROUTES, STATES, bps_apply, bps_make, checksum_ranges,
                           compose, hashes, verify_identity)
from build_capacity_ingress_probe import BONUS_ENTRY, FULL_HEAL, SITES
from build_visual_cape_probe import TRIALS


RENDERERS = {
    'genesis': ('genesis-cape-meter/usa.md', 'EC3EBFF7', 0x2F11FE),
    'genesis-europe': ('genesis-cape-meter/europe.md', 'CB8AFFF8', 0x2F11FE),
    'snes': ('snes-cape-meter/snes_h_candidate.sfc', '9290BAFC', 0x93FC),
}


def owned_ranges(base, target, skip):
    head = None
    for offset, (old, new) in enumerate(zip(base, target, strict=True)):
        if old != new and offset not in skip:
            if head is None:
                head = offset
        elif head is not None:
            yield head, base[head:offset], target[head:offset], {}
            head = None
    if head is not None:
        yield head, base[head:], target[head:], {}


def compose_probe(renderers, directory):
    private = ROOT / 'private'
    for platform, (file, crc, flag) in renderers.items():
        stock, at, old, new = SITES[platform]
        base = (private / stock).read_bytes()
        identity = verify_identity(base, platform)
        health = (private / file).read_bytes()
        if hashes(health)['crc32'] != crc:
            raise GuardError('Unexpected private renderer candidate')
        skip = {offset for start, end in checksum_ranges(platform) for offset in range(start, end)}
        visual = TRIALS['snes' if platform == 'snes-europe' else platform][4]
        edits = {
            'H': list(owned_ranges(base, health, skip)),
            'V': [(offset, bytes.fromhex(before), bytes.fromhex(after), {})
                  for offset, before, after in visual],
            'R': [(offset, bytes.fromhex(before), bytes.fromhex(after), {})
                  for offset, before, after in ((at, old, new), *FULL_HEAL[platform], BONUS_ENTRY[platform])],
        }
        edits['R'].append((flag, b'\0', b'\1', {}))
        targets = {state: compose(base, platform, edits, modules) for state, modules in STATES.items()}
        if targets['H'] != health:
            raise GuardError('Renderer candidate differs from reconstructed private H fixture')
        for order, expected in ((('H', 'R'), 'HR'), (('R', 'H'), 'HR'),
                                (('H', 'V', 'R'), 'HVR'), (('R', 'H', 'V'), 'HVR')):
            if compose(base, platform, edits, order) != targets[expected]:
                raise GuardError('Composition order changed the private fixture')
        output = private / directory / platform
        output.mkdir(parents=True, exist_ok=True)
        for state, target in targets.items():
            (output / f'{state}.{stock.split(".")[-1]}').write_bytes(target)
        for source, target, _ in ROUTES:
            patch = bps_make(targets[source], targets[target], b'Private Redone capacity fixture')
            if bps_apply(targets[source], patch) != targets[target]:
                raise GuardError('Private exact-source route failed')
            (output / f'{source}-to-{target}.bps').write_bytes(patch)
        print(platform, identity['crc32'], 'HR', hashes(targets['HR'])['crc32'],
              'HVR', hashes(targets['HVR'])['crc32'])


if __name__ == '__main__':
    compose_probe(RENDERERS, 'cape-meter-bonus-entry-probe')
