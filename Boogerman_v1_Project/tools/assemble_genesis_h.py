"""Insert the assembled original Genesis H routines in an exact private base."""

import argparse
import json
from pathlib import Path

from build_patches import GuardError, finalize, hashes, verify_identity


HOOKS = {
    0x00796: (bytes.fromhex('610040ea61000e28'), bytes.fromhex('4eb9002f10004e71')),
    0x007D6: (bytes.fromhex('610040aa61000de8'), bytes.fromhex('4eb9002f10004e71')),
    0x0097C: (bytes.fromhex('60000016'), bytes.fromhex('60000028')),
    0x00CA2: (bytes.fromhex('6100002c536a05f4'), bytes.fromhex('4eb9002f11004e71')),
}
CAVE = (0x2F1000, 0x2F1200)
LABELED_CAVE = (CAVE[0], 0x2F1400)
HEART_PICKUP_CAVE = (CAVE[0], 0x2F1600)
HEART_PICKUP_ACTOR = {'genesis': 0x10920, 'genesis-europe': 0x10956}
PICKUP_SPRITE = bytes.fromhex('4eb9000049b603944eb9000049fc180a')
METER_LOADER = {
    'genesis': (0x5784, bytes.fromhex('303c00bc323cd0006100bd08')),
    'genesis-europe': (0x578C, bytes.fromhex('303c00bc323cd0006100bd00')),
}
BOOT_METER = (0x0ED6, bytes.fromhex('208051c9fffc'), bytes.fromhex('4eb9002f1200'))
SECOND_SAT_UPLOAD = {
    'genesis': (0x4E52, 0x4E78, 0x4ECE),
    'genesis-europe': (0x4E5A, 0x4E80, 0x4ED6),
}


def assemble(rom, code, platform, target, labeled_meter=False, meter_tail=False, boot_sat=False,
             heart_pickup=False, split_boot_art=False):
    if platform not in ('genesis', 'genesis-europe'):
        raise GuardError('Expected a Genesis revision')
    base = rom.read_bytes()
    verify_identity(base, platform)
    program = code.read_bytes()
    start, end = LABELED_CAVE if labeled_meter else CAVE
    if split_boot_art and (platform != 'genesis-europe' or not boot_sat or not heart_pickup):
        raise GuardError('Split boot art requires the exact European heart build')
    if heart_pickup:
        if not boot_sat or len(program) < 0x520:
            raise GuardError('Expected the boot-loaded heart pickup and grouped meter')
        start, end = HEART_PICKUP_CAVE
    if not 0x100 < len(program) <= end - start or any(base[start:end]):
        raise GuardError('Unexpected code length or occupied cartridge range')
    built = bytearray(base)
    built[start:start + len(program)] = program
    hooks = dict(HOOKS)
    if boot_sat:
        if not labeled_meter or meter_tail:
            raise GuardError('The boot and SAT experiment requires its own labeled code')
        boot_prefix = BOOT_METER[1]
        if split_boot_art:
            boot_prefix = bytes.fromhex('323c2eff') + boot_prefix
        if not program[0x200:].startswith(boot_prefix):
            raise GuardError('Expected the display initialization replay in the assembled loader')
        offset, upload, after = SECOND_SAT_UPLOAD[platform]
        handler = program[0x300:]
        tail = bytes.fromhex(f'4ef8{after:04x}4eb8{upload:04x}4ef8{after:04x}')
        if not handler[0x50:].startswith(tail):
            raise GuardError('Second SAT handler does not target this ROM revision')
        del hooks[0x07D6]
        hooks[offset] = bytes.fromhex('6100002461000076'), bytes.fromhex('4eb9002f13004e71')
        offset, expected, replacement = BOOT_METER
        hooks[offset] = expected, replacement
    elif labeled_meter:
        offset, expected = METER_LOADER[platform]
        hooks[offset] = expected, bytes.fromhex('4eb9002f12004e714e714e71')
    if meter_tail:
        hooks[0x07D6] = HOOKS[0x07D6][0], bytes.fromhex('4eb9002f13004e71')
    if heart_pickup:
        updated = PICKUP_SPRITE[:6] + bytes.fromhex('01ea') + PICKUP_SPRITE[8:]
        hooks[HEART_PICKUP_ACTOR[platform]] = PICKUP_SPRITE, updated
    for offset, (expected, replacement) in hooks.items():
        stop = offset + len(expected)
        if base[offset:stop] != expected:
            raise GuardError(f'Unexpected hook bytes at {offset:06X}')
        built[offset:stop] = replacement
    result = finalize(built, platform)
    with target.open('xb') as stream:
        stream.write(result)
    return {'base': hashes(base), 'private_candidate': hashes(result)}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('platform', choices=('genesis', 'genesis-europe'))
    parser.add_argument('rom', type=Path)
    parser.add_argument('code', type=Path)
    parser.add_argument('target', type=Path)
    parser.add_argument('--labeled-meter', action='store_true', help='Build the original labeled top-center HUD trial')
    parser.add_argument('--meter-tail', action='store_true', help='Use the private persistent-SAT experiment')
    parser.add_argument('--boot-sat', action='store_true', help='Use the private boot loader and partial SAT experiment')
    parser.add_argument('--heart-pickup', action='store_true', help='Replace the health pickup graphics')
    parser.add_argument('--split-boot-art', action='store_true',
                        help='Write European HUD and pickup art during the display clear')
    args = parser.parse_args()
    if args.meter_tail and not args.labeled_meter:
        parser.error('--meter-tail requires --labeled-meter')
    if args.boot_sat and (not args.labeled_meter or args.meter_tail):
        parser.error('--boot-sat requires --labeled-meter and cannot be used with --meter-tail')
    print(json.dumps(assemble(args.rom, args.code, args.platform, args.target, args.labeled_meter,
                              args.meter_tail, args.boot_sat, args.heart_pickup, args.split_boot_art), indent=2))
