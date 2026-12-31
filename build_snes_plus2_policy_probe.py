"""Build an exact-offset +2 healing policy comparison without release outputs."""

import argparse
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / 'Boogerman_v1_Project/tools'))
from build_patches import GuardError, finalize, hashes, verify_identity
from build_capacity_ingress_probe import SITES, apply_guarded


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('asar', type=Path)
    args = parser.parse_args()
    name, *ingress = SITES['snes']
    private = ROOT / 'private'
    clean = (private / name).read_bytes()
    verify_identity(clean, 'snes')
    start, end = 0x10C4, 0x10F9
    expected = bytes.fromhex('9c3a029c3802adf80ec90200b011a902008df80ead460329feff8d46038015'
                             'a903008df80ea9feff8d3a02ad46030901008d46036b')
    if clean[start:end] != expected:
        raise GuardError('Unexpected stock native SNES pickup effect')
    base = apply_guarded(clean, (ingress,))
    output = private / 'capacity-ingress-probe/plus2-snes_usa.sfc'
    output.write_bytes(base)
    subprocess.run([str(args.asar), '--fix-checksum=off', str(ROOT / 'snes_plus2_policy_probe.asm'),
                    str(output)], check=True, timeout=30)
    edited = output.read_bytes()
    if edited[:start] != base[:start] or edited[end:] != base[end:]:
        raise GuardError('The +2 fixture changed bytes outside the native pickup function')
    finished = finalize(edited, 'snes')
    output.write_bytes(finished)
    print(hashes(finished))


if __name__ == '__main__':
    main()
