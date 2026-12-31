"""Build private controls that retain ammo through nonlethal Deodor Ant contact."""

import argparse
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory


ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / 'Boogerman_v1_Project/tools'))
from build_patches import GuardError, finalize, hashes, verify_identity


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('candidate_grid', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('asar', type=Path)
    parser.add_argument('--snes-r-only', action='store_true',
                        help='Use exact SNES five-HP controls without the HUD that occupies the helper range')
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    tools = ROOT / 'private/m68k-tools'
    command = ('export LD_LIBRARY_PATH="$PWD"; '
               './assemble -m68000 -o ../ant-lethal-gas-probe.o ../../genesis_ant_lethal_gas_probe.s && '
               './link --entry=DeodorAntContact -Ttext=0x2f1560 --oformat=binary '
               '-o ../ant-lethal-gas-probe.code ../ant-lethal-gas-probe.o')
    subprocess.run(['wsl', '-e', 'sh', '-c', command], cwd=tools, check=True, timeout=30)
    helper = (tools.parent / 'ant-lethal-gas-probe.code').read_bytes()

    snes_candidates = ('91FDE25B', '1057F645') if args.snes_r_only else ('27247AC1', '57816DA8')
    for revision, offset, cave, limit, crc, ext in (
        ('genesis', 0x1B408, 0x2F1560, 0x2F1600, '88597330', '.md'),
        ('genesis-europe', 0x1B43E, 0x2F1560, 0x2F1600, '6CC6BEAF', '.md'),
        ('snes', 0x1F978, 0x93C0, 0x93FC, snes_candidates[0], '.sfc'),
        ('snes-europe', 0x1F978, 0x93C0, 0x93FC, snes_candidates[1], '.sfc'),
    ):
        folder = args.candidate_grid / revision
        clean = (folder / f'clean{ext}').read_bytes()
        verify_identity(clean, revision)
        state = 'R' if ext == '.sfc' and args.snes_r_only else 'HR'
        rom = (folder / f'{state}{ext}').read_bytes()
        if hashes(rom)['crc32'] != crc or any(clean[cave:limit]) or any(rom[cave:limit]):
            raise GuardError(f'Unexpected {state} identity or occupied contact helper range for {revision}')
        if ext == '.md':
            expected = bytes.fromhex('13FC000000FF023E303C00014EB9000036BA')
            if rom[offset:offset + len(expected)] != expected or not 0 < len(helper) <= limit - cave:
                raise GuardError(f'Unexpected original contact or helper size for {revision}')
            replacement = bytes.fromhex('4EB9') + cave.to_bytes(4, 'big') + bytes.fromhex('4E71') * 6
            edited = bytearray(rom)
            edited[offset:offset + len(replacement)] = replacement
            edited[cave:cave + len(helper)] = helper
        else:
            with TemporaryDirectory() as directory:
                working = Path(directory) / 'ant.sfc'
                working.write_bytes(rom)
                subprocess.run([args.asar.resolve(), '--fix-checksum=off',
                                ROOT / 'snes_ant_lethal_mucus_probe.asm', working], check=True, timeout=30)
                edited = working.read_bytes()
            if (len(edited) != len(rom) or edited[:cave] != rom[:cave] or
                edited[limit:offset] != rom[limit:offset] or edited[offset + 15:] != rom[offset + 15:]):
                raise GuardError(f'Contact trial changed bytes outside the guarded ranges for {revision}')
        image = finalize(edited, revision)
        (args.output / f'{revision}{ext}').write_bytes(image)
        print(revision, hashes(image))


if __name__ == '__main__':
    main()
