"""Execute exact private ROM cape routines on a 68000 CPU fixture."""

import argparse
from pathlib import Path
import sys

from unicorn import Uc, UC_ARCH_M68K, UC_MODE_BIG_ENDIAN
from unicorn.m68k_const import UC_CPU_M68K_M68000, UC_M68K_REG_A7, UC_M68K_REG_SR

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / 'Boogerman_v1_Project/tools'))
from build_patches import hashes, verify_identity
from build_capacity_ingress_probe import SITES, FULL_HEAL, apply_guarded
from build_patches import finalize


def exercise(image, hp):
    machine = Uc(UC_ARCH_M68K, UC_MODE_BIG_ENDIAN)
    machine.ctl_set_cpu_model(UC_CPU_M68K_M68000)
    machine.mem_map(0, len(image))
    machine.mem_map(0xFF0000, 0x10000)
    machine.mem_write(0, image)
    stack = 0xFFFE00
    returned = 0x003700
    machine.reg_write(UC_M68K_REG_SR, 0x2000)
    machine.reg_write(UC_M68K_REG_A7, stack)
    machine.mem_write(stack, returned.to_bytes(4, 'big'))
    machine.mem_write(0xFF1A3E, hp.to_bytes(2, 'big'))
    machine.mem_write(0xFF024A, b'\x01')
    machine.mem_write(0xFF05E2, b'\x00\x14')
    machine.emu_start(0x003680, returned, count=32)
    if machine.reg_read(UC_M68K_REG_A7) != stack + 4:
        raise RuntimeError('The native cape routine did not return cleanly')
    return (int.from_bytes(machine.mem_read(0xFF1A3E, 2), 'big'),
            machine.mem_read(0xFF024A, 1)[0],
            int.from_bytes(machine.mem_read(0xFF05E2, 2), 'big'))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--plus-two', type=Path, help='Compare private R-only policy candidates')
    args = parser.parse_args()
    private = ROOT / 'private'
    for platform in ('genesis', 'genesis-europe'):
        name, *ingress = SITES[platform]
        clean = (private / name).read_bytes()
        verify_identity(clean, platform)
        candidate = (private / 'capacity-ingress-probe' / f'full-heal-{name}').read_bytes()
        if candidate != finalize(apply_guarded(clean, (ingress, *FULL_HEAL[platform])), platform):
            raise RuntimeError('Unexpected fixture image')
        for image, maximum in ((clean, 2), (candidate, 4)):
            for hp in range(1, maximum + 2):
                observed = exercise(image, hp)
                expected = (maximum, 0, 0x14) if hp < maximum else (maximum + 1, 0xFE, 0x15)
                if observed != expected:
                    raise RuntimeError(f'{platform} HP {hp}: expected {expected}, observed {observed}')
                print(platform, hashes(image)['crc32'], hp, *observed)
        if args.plus_two:
            stage = private / 'clean-heart/main' / platform
            full = (stage / 'R.md').read_bytes()
            alternate = (args.plus_two / f'{platform}.md').read_bytes()
            for hp in range(1, 6):
                normal = exercise(full, hp)
                result = exercise(alternate, hp)
                expected = (3, *normal[1:]) if hp == 1 else normal
                if result != expected:
                    raise RuntimeError(f'{platform} HP {hp}: expected {expected}, observed {result}')
                print(platform, 'matched handler fixture', hp, 'full', normal, 'plus two', result)


if __name__ == '__main__':
    main()
