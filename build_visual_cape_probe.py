"""Build private, exact H and HV presentation probes with disjoint edits."""

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / 'Boogerman_v1_Project/tools'))

from build_patches import GuardError, bps_apply, bps_make, finalize, hashes, verify_identity


TRIALS = {
    'genesis': ('genesis_usa.md', 'visual-cape-probe/usa-h.md', '42AFF038', 'usa-hv.md',
                ((0x978, '6700002c', '6600001a'), (0x2F11FF, '00', '01'))),
    'genesis-europe': ('genesis_europe.md', 'visual-cape-probe/europe-h.md', '260456AD', 'europe-hv.md',
                       ((0x978, '6700002c', '6600001a'), (0x2F11FF, '00', '01'))),
    'snes': ('snes_usa.sfc', 'snes-cape-option-probe/snes_h_candidate.sfc', '22EAE4E1', 'snes-hv.sfc',
             ((0x93FE, '00', '01'),)),
}


def main():
    private = ROOT / 'private'
    for platform, (stock_file, health_file, health_crc, target_name, edits) in TRIALS.items():
        base = (private / stock_file).read_bytes()
        health = (private / health_file).read_bytes()
        verify_identity(base, platform)
        if hashes(health)['crc32'] != health_crc:
            raise GuardError('Unexpected exact H probe image')
        result = bytearray(health)
        for offset, expected, replacement in edits:
            old, new = bytes.fromhex(expected), bytes.fromhex(replacement)
            span = slice(offset, offset + len(old))
            if base[span] != old or health[span] != old:
                raise GuardError(f'V overlaps H or the original at {offset:06X}')
            result[span] = new
        visual = finalize(result, platform)
        target = private / 'visual-cape-probe' / target_name
        target.write_bytes(visual)
        for name, source in (('clean-to-hv', base), ('h-to-hv', health)):
            patch = bps_make(source, visual)
            if bps_apply(source, patch) != visual:
                raise GuardError('BPS output does not match the private visual probe')
            target.with_suffix(f'.{name}.bps').write_bytes(patch)
        print(platform, hashes(visual))


if __name__ == '__main__':
    main()
