"""Package three independently verified Healthbar Only BPS development files."""

import argparse
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile


root = Path(__file__).resolve().parent
private = root / 'private'
outputs = root.parent / 'outputs'
destination = outputs / 'Boogerman_Redone_Healthbar_Only_Development.zip'
qa = outputs / 'Boogerman_Redone_Healthbar_Only_QA.md'
builds = (
    ('Genesis_USA', 'genesis-cape-meter/usa-dev', 'genesis_usa.md', 'genesis-cape-meter/usa.md'),
    ('Genesis_Europe', 'genesis-cape-meter/europe-dev', 'genesis_europe.md', 'genesis-cape-meter/europe.md'),
    ('SNES_USA', 'snes-cape-meter', 'snes_usa.sfc', 'snes-cape-meter/snes_h_candidate.sfc'),
)
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--current-preview', action='store_true')
if parser.parse_args().current_preview:
    destination = outputs / 'Boogerman_Redone_Health_Bar_Only_Preview.zip'
    qa = outputs / 'Boogerman_Redone_Health_Bar_Only_Preview_QA.md'
    builds = (
        ('Genesis_USA', 'reviewed-h-preview/genesis', 'genesis_usa.md', 'cape-meter-grouped-sat-probe/genesis/H.md'),
        ('Genesis_Europe', 'reviewed-h-preview/genesis-europe', 'genesis_europe.md', 'cape-meter-grouped-sat-probe/genesis-europe/H.md'),
        ('SNES_USA', 'reviewed-h-preview/snes', 'snes_usa.sfc', 'cape-meter-warm-status-probe/snes/H.sfc'),
    )


def sha(data):
    return hashlib.sha256(data).hexdigest()


with TemporaryDirectory(dir=root) as tmp:
    staging = Path(tmp) / destination.name
    expected = {'README_and_QA.md', 'SHA256SUMS.txt'}
    checksums = []
    with ZipFile(staging, 'x', compression=ZIP_DEFLATED) as archive:
        archive.write(qa, 'README_and_QA.md')
        for region, name, base_name, target_name in builds:
            folder = private / name
            base, target = (private / base_name).read_bytes(), (private / target_name).read_bytes()
            readback = (folder / ('flips-roundtrip.sfc' if region == 'SNES_USA' else 'flips-roundtrip.md')).read_bytes()
            patch, = (folder / 'bps').glob('*.bps')
            payload = patch.read_bytes()
            report = json.loads((folder / 'bps/development_report.json').read_text())
            assert report['status'] == 'DEVELOPMENT_ONLY' and report['state'] == 'H'
            assert sha(base) == report['base']['sha256']
            assert sha(target) == report['target']['sha256'] and target == readback
            assert sha(payload) == report['patch']['sha256']
            assert f"`{report['target']['crc32']}` | `{sha(target)}`" in qa.read_text(encoding='utf-8')
            filename = f'Boogerman_Redone_Healthbar_Only_{region}_Development.bps'
            checksums.append(f'{sha(payload)}  {filename}')
            archive.writestr(filename, payload)
            expected.add(filename)
        archive.writestr('SHA256SUMS.txt', '\n'.join(checksums) + '\n')
    with ZipFile(staging) as archive:
        assert archive.testzip() is None and set(archive.namelist()) == expected
        for expected_line in checksums:
            expected_sha, _, name = expected_line.partition('  ')
            assert sha(archive.read(name)) == expected_sha
    staging.replace(destination)
