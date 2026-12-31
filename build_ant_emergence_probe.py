"""Build exact controls that defer damage through Deodor Ant's rising animation."""

import argparse
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / 'Boogerman_v1_Project/tools'))
from build_patches import GuardError, finalize, hashes, verify_identity


SNES_RISE = bytes.fromhex('224818C09009A90100852822F910C0223318C0')
GENESIS_RISE = bytes.fromhex('303C00014EB900003A2E6700000C303C00014EB9000036BA4EB900003A14')
CONTROLS = (
    ('genesis', '.md', 0x1944A, GENESIS_RISE, 10, 0x60, '8DA83870', '88597330'),
    ('genesis-europe', '.md', 0x19480, GENESIS_RISE, 10, 0x60, '794D0055', '6CC6BEAF'),
    ('snes', '.sfc', 0x1E50E, SNES_RISE, 4, 0x80, '91FDE25B', 'F73044A8'),
    ('snes-europe', '.sfc', 0x1E50E, SNES_RISE, 4, 0x80, '1057F645', 'AC81534C'),
)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('candidate_grid', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)

    for region, suffix, start, guard, branch, opcode, r_crc, hr_crc in CONTROLS:
        directory = args.candidate_grid / region
        stock = (directory / f'clean{suffix}').read_bytes()
        verify_identity(stock, region)
        native = slice(start, start + len(guard))
        if stock[native] != guard:
            raise GuardError(f'Unexpected native emergence routine for {region}')
        for state, crc in (('R', r_crc), ('HR', hr_crc)):
            image = (directory / f'{state}{suffix}').read_bytes()
            if hashes(image)['crc32'] != crc or image[native] != guard:
                raise GuardError(f'Unexpected {region} {state} emergence control')
            edited = bytearray(image)
            # Use the original no-contact branch destination during ascent.
            edited[start + branch] = opcode
            candidate = finalize(edited, region)
            (args.output / f'{region}-{state}{suffix}').write_bytes(candidate)
            print(region, state, hashes(candidate))


if __name__ == '__main__':
    main()
