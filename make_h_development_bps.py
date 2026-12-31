"""Create an exact-source H development patch from a reviewed private candidate."""

import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent / 'Boogerman_v1_Project/tools'))
from build_patches import (GuardError, bps_apply, checked_edits, compose, make_development,
                           verify_identity)
import assemble_genesis_h as md
import assemble_snes_h as snes


SNES_EDITS = {
    0x00B0: 'Use native red when settled at critical health',
    0x03F9: 'Keep cape-color output red during the native bonus palette cycle',
    0x4ECF: 'Append cape HUD characters to the forced-blank native asset transfer',
    0x8171: 'Prepare health cells before the native score-row transfer',
    0x8183: 'Prepare health cells before the native paused score-row transfer',
}
GENESIS_EDITS = {
    0x00796: 'Add health pips after the native first game-loop sprite build',
    0x007D6: 'Add health pips after the native game-loop sprite builder',
    0x0097C: 'Use the original red color path after critical hit recovery ends',
    0x00CA2: 'Keep cape-color output red through the original bonus palette cycle',
}


def build(args):
    base, target = args.base.read_bytes(), args.candidate.read_bytes()
    identity = verify_identity(base, args.platform)
    if len(target) != len(base):
        raise GuardError('Expected a fixed-size reviewed candidate')
    if args.platform == 'snes':
        hook_bytes, purposes, cave = snes.HOOKS, SNES_EDITS, snes.CAVE
        if args.warm_status:
            offset, original = snes.WARM_STATUS_HOOK
            hook_bytes = {**hook_bytes, offset: original}
            purposes = {**purposes, offset: 'Restore the ordinary display status at a post-credits new game'}
    else:
        hook_bytes = {offset: pair[0] for offset, pair in md.HOOKS.items()}
        purposes, cave = GENESIS_EDITS, md.CAVE
        if args.boot_sat:
            offset, original, _ = md.BOOT_METER
            transfer, _, _ = md.SECOND_SAT_UPLOAD[args.platform]
            del hook_bytes[0x007D6]
            hook_bytes[offset] = original
            hook_bytes[transfer] = bytes.fromhex('6100002461000076')
            purposes = {**purposes, offset: 'Load the original HP cape glyphs at display initialization',
                        transfer: 'Preserve the spare meter sprites in the second native SAT upload'}
            cave = md.LABELED_CAVE
        elif args.labeled_genesis:
            loader_offset, original = md.METER_LOADER[args.platform]
            hook_bytes[loader_offset] = original
            purposes = {**purposes, loader_offset: 'Append original HP cape glyphs to the native HUD graphics load'}
            cave = md.LABELED_CAVE
    for offset, expected in hook_bytes.items():
        if base[offset:offset + len(expected)] != expected:
            raise GuardError(f'Unexpected original bytes at {offset:#x}')
    start, end = cave
    used = len(target[start:end].rstrip(b'\x00'))
    if not used:
        raise GuardError('No assembled code was found')
    if args.platform == 'snes' and base[0x93FC:0x9400] != target[0x93FC:0x9400]:
        raise GuardError('H must leave the SNES V and R settings available')
    ranges = [(offset, len(expected), purposes[offset]) for offset, expected in hook_bytes.items()]
    if args.labeled_genesis or args.boot_sat:
        settings = slice(0x2F11FE, 0x2F1200)
        if base[settings] != target[settings]:
            raise GuardError('H must leave both V and R presentation settings available')
        if start + used <= settings.stop:
            raise GuardError('The labeled Genesis HUD graphics code is missing')
        ranges.extend(((start, settings.start - start, 'Health bar and fixed cape renderer'),
                       (settings.stop, start + used - settings.stop, 'Original cape art and HUD tile loader')))
    else:
        ranges.append((start, used, 'Reviewed original Healthbar Only code and presentation data'))
    manifest = {'platform': args.platform, 'base_crc32': identity['crc32'], 'module': 'H',
                'status': 'verified', 'review': args.review, 'edits': []}
    for offset, length, purpose in ranges:
        stop = offset + length
        manifest['edits'].append({'offset': offset, 'expected': base[offset:stop].hex(),
                                  'replacement': target[offset:stop].hex(), 'purpose': purpose,
                                  'trace_id': args.trace, 'qa_id': args.qa})
    edits = checked_edits(base, args.platform, (manifest,), required=('H',))
    if compose(base, args.platform, edits, ('H',)) != target:
        raise GuardError('Candidate differs from the independently guarded composition')
    args.manifests.mkdir(parents=True, exist_ok=False)
    with (args.manifests / 'H.json').open('x', encoding='utf-8') as stream:
        json.dump(manifest, stream, indent=2)
    report = make_development(args.base, args.platform, args.manifests, args.out, 'H')
    patch, = args.out.glob('*.bps')
    if bps_apply(base, patch.read_bytes()) != target:
        raise GuardError('BPS did not produce the reviewed candidate')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('platform', choices=('genesis', 'genesis-europe', 'snes'))
    parser.add_argument('base', type=Path)
    parser.add_argument('candidate', type=Path)
    parser.add_argument('manifests', type=Path)
    parser.add_argument('out', type=Path)
    parser.add_argument('--review', required=True)
    parser.add_argument('--trace', required=True)
    parser.add_argument('--qa', required=True)
    parser.add_argument('--labeled-genesis', action='store_true')
    parser.add_argument('--boot-sat', action='store_true')
    parser.add_argument('--warm-status', action='store_true')
    args = parser.parse_args()
    if (args.labeled_genesis or args.boot_sat) and args.platform == 'snes':
        parser.error('The Genesis renderer options require a Genesis revision')
    if args.warm_status and args.platform != 'snes':
        parser.error('--warm-status requires SNES')
    build(args)
