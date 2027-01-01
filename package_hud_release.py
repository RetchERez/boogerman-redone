"""Create the Genesis and SNES BPS archives from complete v1.0 HUD manifests."""

import argparse
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile


PROJECT = Path(__file__).resolve().parent / 'Boogerman_v1_Project'
sys.path.insert(0, str(PROJECT / 'tools'))
from build_patches import GuardError, make_hud_release


CONSOLES = {
    'Genesis': (('USA', 'genesis', 'genesis_usa.md'),
                ('Europe', 'genesis-europe', 'genesis_europe.md')),
    'SNES': (('USA', 'snes', 'snes_usa.sfc'),
             ('Europe', 'snes-europe', 'snes_europe.sfc')),
}


def readme(console, reports, *, version='1.0'):
    lines = [
        f'# Boogerman: Redone v{version} for {console}',
        '',
        'By RetchERezzed',
        '',
        'Main adds a heart HUD and replaces the health pickup artwork with hearts. '
        'The player cape stays red outside the original damage flash. '
        'Gameplay balance follows the original cartridge.',
        '',
        'Apply Main to the matching clean headerless cartridge with a BPS patcher. '
        'To use the original health-dependent cape colors, apply Main with Default Health Cape '
        'to a clean cartridge, or apply the Default Health Cape add-on to the exact Main build.',
        '',
        'Start from the listed source for the patch you choose. Use one clean-base patch per cartridge.',
    ]
    if console == 'Genesis' and version == '1.1':
        lines.extend(('', '## v1.1 changes', '',
                      'Fixed hearts disappearing or showing unrelated graphics in later areas. '
                      'The HUD uses separate graphics tiles, and heart pickups use the original item loader. '
                      'To update from v1.0, apply your chosen v1.1 patch to a fresh clean copy.'))
    if console == 'Genesis' and version == '1.2':
        lines.extend(('', '## v1.2 changes', '',
                      'The top-center heart meter uses larger, brighter icons. '
                      'Red hearts show regular health and gold marks the earned bonus. '
                      'To update, apply your chosen v1.2 patch to a fresh clean copy.'))
    for folder, report in reports:
        lines.extend(('', f'## {folder}', '',
                      '| Image | Bytes | CRC32 | SHA-256 |', '| --- | ---: | --- | --- |'))
        for state, title in (('clean', 'Clean cartridge'), ('H', 'Main'),
                             ('HV', 'Main with Default Health Cape')):
            identity = report['states'][state]['hashes']
            lines.append(f'| {title} | {identity["size"]:,} | `{identity["crc32"]}` | `{identity["sha256"]}` |')
    return '\n'.join(lines) + '\n'


def package(roms, manifests, qa, output, *, version='1.0', consoles=tuple(CONSOLES)):
    evidence = qa.read_text(encoding='utf-8')
    if not evidence.strip():
        raise GuardError('QA results file is empty')
    if output.exists():
        raise GuardError('Output exists; use a fresh directory')
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix='.boogerman-hud-', dir=output.parent) as temporary:
        stage = Path(temporary)
        archives = stage / 'packages'
        archives.mkdir()
        for console in consoles:
            revisions = CONSOLES[console]
            reports = []
            name = f'Boogerman_Redone_{console}_v{version}.zip'
            expected = {'README.md', 'QA.md'}
            with ZipFile(archives / name, 'x', compression=ZIP_DEFLATED) as archive:
                for folder, platform, file in revisions:
                    work = stage / platform
                    report = make_hud_release(roms / file, platform, manifests / platform, work, version=version)
                    for patch in report['patches']:
                        filename = patch['file']
                        member = f'{folder}/{filename}'
                        archive.write(work / filename, member)
                        expected.add(member)
                    reports.append((folder, report))
                archive.writestr('README.md', readme(console, reports, version=version))
                archive.writestr('QA.md', evidence)
            with ZipFile(archives / name) as archive:
                if archive.testzip() is not None or set(archive.namelist()) != expected:
                    raise GuardError(f'Unexpected files or damaged entries in {name}')
        if output.exists():
            raise GuardError('Output appeared during packaging')
        archives.rename(output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('roms', type=Path)
    parser.add_argument('qa', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--manifests', type=Path, default=PROJECT / 'manifests')
    args = parser.parse_args()
    try:
        package(args.roms, args.manifests, args.qa, args.output)
    except (GuardError, OSError, ValueError, KeyError) as error:
        parser.exit(2, f'BLOCKED: {error}\n')


if __name__ == '__main__':
    main()
