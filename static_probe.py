"""Private Capstone listings for exact-base research leads."""

from pathlib import Path

import capstone as cs

from verify_inputs import INPUTS, hashes, verify_identity


root = Path(__file__).parent / 'private'
genesis = (root / 'genesis_usa.md').read_bytes()
europe = (root / 'genesis_europe.md').read_bytes()
snes = (root / 'snes_usa.sfc').read_bytes()
verify_identity(genesis, 'genesis')
verify_identity(snes, 'snes')
expected_europe = next(expected for platform, region, _, expected in INPUTS
                       if (platform, region) == ('genesis', 'Europe'))
europe_hashes = hashes(europe)
assert all(europe_hashes[key] == value for key, value in expected_europe.items())
configurations = (
    ('68k-usa', genesis, cs.CS_ARCH_M68K, cs.CS_MODE_M68K_000 | cs.CS_MODE_BIG_ENDIAN,
     0, ((0x0964, 0x09B8), (0x0A98, 0x0AD2), (0x0C84, 0x0CE6), (0x0D80, 0x0DB6), (0x3620, 0x3790), (0x4882, 0x496F), (0x644C, 0x64FA), (0x6ABA, 0x6BE0),
         (0x7F80, 0x8000), (0x3202, 0x3248), (0xA058, 0xA0AE), (0xD566, 0xD5B0), (0x76E, 0x808),
         (0x14B0, 0x15C4), (0x15C4, 0x1620), (0x39EC, 0x3AC0), (0x4E2A, 0x4E70), (0x4FC0, 0x5060),
         (0x577C, 0x57AA))),
    ('68k-europe', europe, cs.CS_ARCH_M68K, cs.CS_MODE_M68K_000 | cs.CS_MODE_BIG_ENDIAN,
     0, ((0x76E, 0x808), (0x0A98, 0x0AD2), (0x3202, 0x3248), (0x3620, 0x3790), (0x4882, 0x496F), (0x7FB6, 0x8036), (0xA08E, 0xA0E4),
         (0x14B0, 0x15C4), (0x15C4, 0x1620), (0x4E2A, 0x4E70), (0x4FC0, 0x5060), (0x5784, 0x57B2))),
    ('65816-mx16', snes, cs.CS_ARCH_MOS65XX,
     cs.CS_MODE_MOS65XX_65816_LONG_MX,
     0xC00000, ((0x0080, 0x00F4), (0x0190, 0x01BF), (0x03E9, 0x04AA), (0x1007, 0x10C4), (0x10C4, 0x10FA), (0x1100, 0x114B), (0x113F, 0x1178), (0x1212, 0x1280), (0x1833, 0x18CE), (0x33D0, 0x33F5), (0x4EAE, 0x4F18),
                (0x3670, 0x3766), (0x5108, 0x5128), (0x5161, 0x51A2), (0x8154, 0x81A0), (0x8318, 0x8361),
                (0x53DF, 0x54A0), (0x5550, 0x5565), (0x10020, 0x10080), (0x11C90, 0x11D25),
                (0x18979, 0x18A25), (0x2021C, 0x202E0), (0x20FB0, 0x20FE0))),
    ('65816-m8x16', snes, cs.CS_ARCH_MOS65XX, cs.CS_MODE_MOS65XX_65816_LONG_X,
     0xC00000, ((0x82F2, 0x8378), (0x8D90, 0x8DD8))),
)
for label, image, arch, mode, origin, windows in configurations:
    decoder = cs.Cs(arch, mode)
    with (root / f'{label}-lead-disassembly.txt').open('w', encoding='utf-8') as f:
        for start, end in windows:
            print(f'Window {start + origin:06X}; start boundary and widths require trace', file=f)
            for ins in decoder.disasm(image[start:end], start + origin):
                print(f'{ins.address:06X} {ins.mnemonic:10} {ins.op_str}', file=f)
