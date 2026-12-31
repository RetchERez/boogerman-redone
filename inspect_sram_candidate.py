"""Compare the local SRAM patch and Genesis USA H, with a private test composition."""

import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent / 'Boogerman_v1_Project/tools'))
from build_patches import finalize, hashes, verify_identity


def changes(base, target):
    if len(base) != len(target):
        raise ValueError('Expected a fixed-size image for this comparison')
    return {offset for offset, (old, new) in enumerate(zip(base, target)) if old != new}


def ranges(offsets):
    result = []
    for offset in sorted(offsets):
        if result and result[-1][1] == offset:
            result[-1][1] = offset + 1
        else:
            result.append([offset, offset + 1])
    return [[f'{start:06X}', f'{end:06X}'] for start, end in result]


def main(args):
    base, sram, hud = (path.read_bytes() for path in (args.base, args.sram, args.hud))
    verify_identity(base, 'genesis')
    sram_edits, hud_edits = changes(base, sram), changes(base, hud)
    checksum = {0x18E, 0x18F}
    overlap = (sram_edits & hud_edits) - checksum
    combined = None
    if not overlap and args.out:
        data = bytearray(sram)
        for offset in hud_edits - checksum:
            data[offset] = hud[offset]
        combined = finalize(data, 'genesis')
        with args.out.open('xb') as stream:
            stream.write(combined)
    print(json.dumps({'sram_target': hashes(sram), 'h_target': hashes(hud),
                      'sram_ranges': ranges(sram_edits - checksum),
                      'hud_ranges': ranges(hud_edits - checksum),
                      'overlapping_ranges': ranges(overlap),
                      'sram_header': sram[0x1B0:0x1BC].hex(),
                      'combined_private_test': hashes(combined) if combined else None}, indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('base', type=Path)
    parser.add_argument('sram', type=Path)
    parser.add_argument('hud', type=Path)
    parser.add_argument('--out', type=Path)
    main(parser.parse_args())
