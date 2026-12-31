"""Build the private SAT-transfer experiment from verified development targets."""

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / 'Boogerman_v1_Project/tools'))

from assemble_genesis_h import CAVE, HOOKS
from build_patches import finalize, hashes, verify_identity


REGIONS = {
    'usa': ('genesis', 'E7A6EEBC', 0x4E78, '41f900ff38324ef900004fd0'),
    'europe': ('genesis-europe', '449CC728', 0x4E80, '41f900ff38324ef900004fd8'),
}


def main():
    private = ROOT / 'private'
    output = private / 'sat-dma-h-probe'
    for revision, (platform, h_crc, hook, original) in REGIONS.items():
        clean = (private / f'genesis_{revision}.md').read_bytes()
        verified = (private / f'genesis_{revision}_h_finalboss_fix.md').read_bytes()
        verify_identity(clean, platform)
        if hashes(verified)['crc32'] != h_crc:
            raise ValueError('Unexpected Healthbar Only comparison image')
        if clean[hook:hook + 12] != bytes.fromhex(original):
            raise ValueError('Unexpected stock SAT uploader')
        code = (output / f'{revision}.code').read_bytes()
        start, end = CAVE
        bonus = verified[start + 0x100:end].rstrip(b'\x00')
        if not 0 < len(code) <= 0x180 or not 0 < len(bonus) <= 0x80 or any(clean[start:end]):
            raise ValueError('Unexpected experimental footprint')
        result = bytearray(clean)
        for at in (0x0097C, 0x00CA2):
            stock, replacement = HOOKS[at]
            if clean[at:at + len(stock)] != stock or verified[at:at + len(stock)] != replacement:
                raise ValueError('Unexpected cape edit')
        result[0x0097C:0x00980] = HOOKS[0x0097C][1]
        result[0x00CA2:0x00CAA] = bytes.fromhex('4eb9002f11804e71')
        result[hook:hook + 12] = bytes.fromhex('4ef9002f10004e714e714e71')
        result[start:start + len(code)] = code
        result[start + 0x180:start + 0x180 + len(bonus)] = bonus
        candidate = finalize(result, platform)
        (output / f'{revision}.md').write_bytes(candidate)
        print(revision, hashes(candidate))


if __name__ == '__main__':
    main()
