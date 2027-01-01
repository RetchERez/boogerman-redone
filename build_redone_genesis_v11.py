"""Build the verified Redone v1.1 Genesis archive from clean private ROMs."""

import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from package_hud_release import CONSOLES, PROJECT, package
from assemble_genesis_h import HEART_PICKUP_ACTOR, PICKUP_SPRITE, assemble
from build_patches import GuardError, checked_edits, compose, hashes, load_manifests, verify_identity
from heart_pickup_resource import RESOURCE, genesis_resource
from heart_pickup_tiles import encode_pickup
from rewrite_genesis_pickup import rewrite_pickup


VERIFIED = {
    'genesis': (
        'usa-heart-v1.1.code',
        '02d318c10e272478b6840f2df36fefb6d24df930b380ffeac685e94a4137fe9a',
        '72b7bb364f428b0fe1f959194564522c484b57b4b3eafcb08d1942d371cf3d12',
    ),
    'genesis-europe': (
        'europe-heart-split-v1.1.code',
        '4ac94130ac69308eba55533b48cb719fde819b11b917c1a7bfbf50fb2173f209',
        'd8a697f9fb7b225cacc050c16a2da221965c6a137d5ad7bf33cf013b30ffad97',
    ),
}


def prepare_manifests(rom, code_dir, platform, scratch):
    base = rom.read_bytes()
    verify_identity(base, platform)
    hud, cape = load_manifests(PROJECT / 'manifests' / platform, platform, ('H', 'V'))
    checked_edits(base, platform, (hud, cape), required=('H', 'V'))

    code_file, expected_main, expected_cape = VERIFIED[platform]
    stage = scratch / platform
    stage.mkdir()
    trial = stage / 'assembled.md'
    assemble(
        rom, code_dir / code_file, platform, trial, labeled_meter=True, boot_sat=True,
        heart_pickup=True, split_boot_art=platform == 'genesis-europe',
    )
    assembled = trial.read_bytes()
    actor = HEART_PICKUP_ACTOR[platform]
    if base[actor:actor + len(PICKUP_SPRITE)] != PICKUP_SPRITE:
        raise GuardError('Unexpected native health pickup actor')
    edits = []
    for row in hud['edits']:
        start = int(row['offset'], 0)
        if start == actor:
            continue  # v1.1 uses the native actor unchanged
        end = start + len(bytes.fromhex(row['expected']))
        if assembled[start:end] != base[start:end]:
            edits.append({**row, 'replacement': assembled[start:end].hex(),
                          'qa_id': 'V11-GENESIS-HUD'})
    address, resource = genesis_resource(base, RESOURCE)
    if (address, len(resource)) != (0x10B28A, 1755):
        raise GuardError('Unexpected native health pickup resource range')
    pickup = rewrite_pickup(resource, encode_pickup('genesis'))
    edits.append({
        'offset': address,
        'expected': resource.hex(),
        'replacement': pickup.hex(),
        'purpose': 'Use original heart artwork in the native health pickup stream',
        'trace_id': 'V11-GENESIS-RESOURCE-BD',
        'qa_id': 'V11-GENESIS-HUD',
    })
    hud.update(edits=edits, review='Verified v1.1 owned heart HUD tiles and native pickup loader.')
    changes = checked_edits(base, platform, (hud, cape), required=('H', 'V'))
    for modules, expected in ((('H',), expected_main), (('H', 'V'), expected_cape)):
        if hashes(compose(base, platform, changes, modules))['sha256'] != expected:
            raise GuardError(f'{platform} composed image differs from the verified v1.1 image')
    for manifest in (hud, cape):
        (stage / (manifest['module'] + '.json')).write_text(
            json.dumps(manifest, indent=2) + '\n', encoding='utf-8'
        )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('roms', type=Path, help='Folder containing genesis_usa.md and genesis_europe.md')
    parser.add_argument('assembled_code', type=Path, help='Folder with both v1.1 assembled HUD binaries')
    parser.add_argument('qa', type=Path)
    parser.add_argument('output', type=Path, help='New release directory')
    args = parser.parse_args()
    try:
        with TemporaryDirectory(prefix='redone-v11-') as temporary:
            scratch = Path(temporary)
            for _, platform, name in CONSOLES['Genesis']:
                prepare_manifests(args.roms / name, args.assembled_code, platform, scratch)
            package(args.roms, scratch, args.qa, args.output, version='1.1', consoles=('Genesis',))
    except (GuardError, OSError, ValueError, KeyError) as error:
        parser.exit(2, f'BLOCKED: {error}\n')


if __name__ == '__main__':
    main()
