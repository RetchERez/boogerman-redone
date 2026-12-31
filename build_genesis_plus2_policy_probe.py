"""Build the private alternate healing policy on the measured Genesis R states."""

import argparse
from pathlib import Path
import subprocess
import sys


ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / 'Boogerman_v1_Project/tools'))
from assemble_genesis_h import HEART_PICKUP_CAVE
from build_patches import GuardError, finalize, hashes, verify_identity


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    tools = ROOT / 'private/m68k-tools'
    code_at = 0x2F1400
    expected_crcs = {'genesis': '8DA83870', 'genesis-europe': '794D0055'}
    script = ('export LD_LIBRARY_PATH="$PWD"; '
              './assemble -m68000 -o ../plus-two-probe.o ../../genesis_plus2_policy_probe.s && '
              './link --entry=CapeRecoveryPlusTwo -Ttext=0x2f1400 --oformat=binary '
              '-o ../plus-two-probe.code ../plus-two-probe.o')
    subprocess.run(['wsl', '-e', 'sh', '-c', script], cwd=tools, check=True, timeout=30)
    code = (tools.parent / 'plus-two-probe.code').read_bytes()
    end = code_at + len(code)
    if not code or end > HEART_PICKUP_CAVE[1]:
        raise GuardError('The test helper exceeds the observed renderer cave')
    for revision, crc in expected_crcs.items():
        states = ROOT / 'private/clean-heart/main' / revision
        verify_identity((states / 'clean.md').read_bytes(), revision)
        image = bytearray((states / 'R.md').read_bytes())
        if hashes(image)['crc32'] != crc or any(image[code_at:end]):
            raise GuardError(f'Unexpected R image or occupied helper range for {revision}')
        at = 0x3694
        original = bytes.fromhex('33fc000400ff1a3e6000001a')
        if image[at:at + len(original)] != original:
            raise GuardError('Unexpected full-heal instructions')
        image[at:at + 6] = bytes.fromhex('4ef9') + code_at.to_bytes(4, 'big')
        image[at + 6:at + len(original)] = bytes.fromhex('4e71') * 3
        image[code_at:end] = code
        output = finalize(image, revision)
        (args.output / f'{revision}.md').write_bytes(output)
        print(revision, hashes(output))


if __name__ == '__main__':
    main()
