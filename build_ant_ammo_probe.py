"""Build private exact-ROM controls for the Deodor Ant ammo-clear event."""

import argparse
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / 'Boogerman_v1_Project/tools'))
from build_patches import GuardError, finalize, hashes, verify_identity


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('candidate_grid', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    for revision, offset, crc, ext, state in (
        ('genesis', 0x1B408, '8DA83870', '.md', 'R'),
        ('genesis-europe', 0x1B43E, '794D0055', '.md', 'R'),
        ('snes', 0x1F97B, '27247AC1', '.sfc', 'HR'),
        ('snes-europe', 0x1F97B, '57816DA8', '.sfc', 'HR'),
    ):
        variants = args.candidate_grid / revision
        verify_identity((variants / f'clean{ext}').read_bytes(), revision)
        rom = bytearray((variants / f'{state}{ext}').read_bytes())
        if hashes(rom)['crc32'] != crc:
            raise GuardError(f'Unexpected candidate identity for {revision}')
        if ext == '.md':
            clear = bytes.fromhex('13FC000000FF023E')
            next_damage = bytes.fromhex('303C00014EB9000036BA')
            replacement = bytes.fromhex('4E71') * 4
        else:
            clear = bytes.fromhex('8D2402')
            next_damage = bytes.fromhex('A90100852822F910C0')
            replacement = bytes.fromhex('EAEAEA')
        expected = clear + next_damage
        if rom[offset:offset + len(expected)] != expected:
            raise GuardError(f'Unexpected contact damage path at {revision}:{offset:06X}')
        rom[offset:offset + len(clear)] = replacement
        image = finalize(rom, revision)
        (args.output / f'{revision}{ext}').write_bytes(image)
        print(revision, hashes(image))


if __name__ == '__main__':
    main()
