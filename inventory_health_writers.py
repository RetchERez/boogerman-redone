"""Find exact operand signatures for further private health-writer tracing."""

from pathlib import Path
import sys

import capstone as cs

ROOT = Path(__file__).resolve().parent / 'private'
sys.path.insert(0, str(ROOT.parent / 'Boogerman_v1_Project/tools'))
from build_patches import verify_identity

SITES = {
    'snes': ('snes_usa.sfc', 0xC00000, cs.CS_ARCH_MOS65XX, cs.CS_MODE_MOS65XX_65816_LONG_MX,
             {'direct store': '8df80e', 'indexed store': '9df80e', 'direct clear': '9cf80e',
              'indexed clear': '9ef80e', 'direct decrement': 'cef80e', 'indexed decrement': 'def80e',
              'direct increment': 'eef80e', 'indexed increment': 'fef80e'}),
    'genesis': ('genesis_usa.md', 0, cs.CS_ARCH_M68K, cs.CS_MODE_M68K_000 | cs.CS_MODE_BIG_ENDIAN,
                {'literal address': '00ff1a3e'}),
    'genesis-europe': ('genesis_europe.md', 0, cs.CS_ARCH_M68K,
                       cs.CS_MODE_M68K_000 | cs.CS_MODE_BIG_ENDIAN, {'literal address': '00ff1a3e'}),
}


def positions(data, needle):
    offset = data.find(needle)
    while offset >= 0:
        yield offset
        offset = data.find(needle, offset + 1)


def main():
    for platform, (file, base, arch, mode, signatures) in SITES.items():
        data = (ROOT / file).read_bytes()
        verify_identity(data, platform)
        decoder = cs.Cs(arch, mode)
        print(platform)
        for name, encoded in signatures.items():
            needle = bytes.fromhex(encoded)
            for address in positions(data, needle):
                if platform == 'snes':
                    print(f'  {address + base:06X} {name}')
                    continue
                if address % 2:
                    continue
                for back in (2, 4):
                    start = address - back
                    script = list(decoder.disasm(data[start:address + len(needle)], start, count=1))
                    if script and script[0].size == len(needle) + back and '$ff1a3e' in script[0].op_str:
                        inst = script[0]
                        print(f'  {inst.address:06X} {inst.mnemonic:8} {inst.op_str}')
        if platform == 'snes':
            for destination in range(0x10B0, 0x10D5):
                call = b'\x22' + destination.to_bytes(2, 'little') + b'\xC0'
                for at in positions(data, call):
                    print(f'  Long call candidate {base + at:06X} to C0:{destination:04X}')


if __name__ == '__main__':
    main()
