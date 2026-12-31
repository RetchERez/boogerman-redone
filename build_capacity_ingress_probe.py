"""Build private first-spawn and native full-heal diagnostics."""

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / 'Boogerman_v1_Project/tools'))
from build_patches import GuardError, finalize, hashes, verify_identity


SITES = {
    'genesis': ('genesis_usa.md', 0x7FD8, '397c00020030', '397c00040030'),
    'genesis-europe': ('genesis_europe.md', 0x800E, '397c00020030', '397c00040030'),
    'snes': ('snes_usa.sfc', 0x1004C, 'a902009df80e', 'a904009df80e'),
    'snes-europe': ('snes_europe.sfc', 0x1004C, 'a902009df80e', 'a904009df80e'),
}

FULL_HEAL = {
    'genesis': ((0x3688, '0c79000200ff1a3e', '0c79000400ff1a3e'),
                (0x3694, '33fc000200ff1a3e', '33fc000400ff1a3e'),
                (0x36A0, '33fc000300ff1a3e', '33fc000500ff1a3e')),
    'snes': ((0x10CD, 'c90200', 'c90400'),
             (0x10D2, 'a902008df80e', 'a904008df80e'),
             (0x10E3, 'a903008df80e', 'a905008df80e')),
}
FULL_HEAL['genesis-europe'] = FULL_HEAL['genesis']
FULL_HEAL['snes-europe'] = FULL_HEAL['snes']

# The native flag chooses this branch. Only its hard-coded bonus HP changes.
BONUS_ENTRY = {
    'genesis': (0x7FEA, '397c00030030', '397c00050030'),
    'genesis-europe': (0x8020, '397c00030030', '397c00050030'),
    'snes': (0x1005D, 'a903009df80e', 'a905009df80e'),
    'snes-europe': (0x1005D, 'a903009df80e', 'a905009df80e'),
}


def apply_guarded(base, rows):
    result = bytearray(base)
    for at, expected, edited in rows:
        old, new = bytes.fromhex(expected), bytes.fromhex(edited)
        if result[at:at + len(old)] != old or len(old) != len(new):
            raise GuardError(f'Unexpected original health instruction at {at:06X}')
        result[at:at + len(old)] = new
    return result


def main():
    private = ROOT / 'private'
    output = private / 'capacity-ingress-probe'
    output.mkdir(exist_ok=True)
    for platform, (name, at, expected, edited) in SITES.items():
        base = (private / name).read_bytes()
        verify_identity(base, platform)
        ingress = (at, expected, edited)
        trial = finalize(apply_guarded(base, (ingress,)), platform)
        (output / name).write_bytes(trial)
        full_heal = finalize(apply_guarded(base, (ingress, *FULL_HEAL[platform])), platform)
        (output / f'full-heal-{name}').write_bytes(full_heal)
        print(platform, 'ingress', hashes(trial)['crc32'], 'full recovery', hashes(full_heal))
        carry = finalize(apply_guarded(base, (ingress, *FULL_HEAL[platform], BONUS_ENTRY[platform])), platform)
        (output / f'bonus-entry-{name}').write_bytes(carry)
        print(platform, 'bonus-entry fixture', hashes(carry)['crc32'])


if __name__ == '__main__':
    main()
