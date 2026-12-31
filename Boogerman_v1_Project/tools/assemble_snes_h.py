"""Build a private SNES Redone healthbar candidate for emulator review."""

from pathlib import Path
import argparse
import json
import shutil
import struct
import subprocess

from build_patches import GuardError, finalize, hashes, verify_identity
from heart_pickup_tiles import encode_pickup
from healthbar_tiles import HEALTH_DIGITS, HEART_TILES, LABELED_TILES, TILES, encode_snes, labeled_strip, slots, snes_shared_score_strip


HOOKS = {
    0x00B0: bytes.fromhex('ad3a02d00d8023'),
    0x03F9: bytes.fromhex('202a04'),
    0x4ECF: bytes.fromhex('207f35'),
    0x8171: bytes.fromhex('201883'),
    0x8183: bytes.fromhex('201883'),
}
CAVE = (0x9000, 0x9400)
WARM_STATUS_HOOK = (0x1458E, bytes.fromhex('a900008d1e02'))
NATIVE_CAPE_OAM_HOOK = (0x8191, bytes.fromhex('9c0221'))
SNES_PICKUP_HOOKS = {
    0x4EB9: bytes.fromhex('204b51'),
    0x18A09: bytes.fromhex('4e204e604c204c60'),
}


def assemble(rom, asar, staging, cape_option=False, capacity_probe=False, labeled_meter=False,
             warm_status=False, platform='snes', native_cape=False, heart_pickup=False,
             score_shadow_heart_trial=False, queued_heart_trial=False, stage_art_dma=False):
    base = rom.read_bytes()
    if platform not in ('snes', 'snes-europe'):
        raise GuardError('Expected an SNES revision')
    verify_identity(base, platform)
    hooks = dict(HOOKS)
    if warm_status:
        if not labeled_meter:
            raise GuardError('The warm status experiment requires the labeled meter')
        hooks[WARM_STATUS_HOOK[0]] = WARM_STATUS_HOOK[1]
    if native_cape:
        if not labeled_meter or not capacity_probe:
            raise GuardError('The native-cape trial requires the labeled meter and capacity descriptor')
        hooks[NATIVE_CAPE_OAM_HOOK[0]] = NATIVE_CAPE_OAM_HOOK[1]
    if heart_pickup:
        if not labeled_meter or native_cape or not warm_status:
            raise GuardError('The heart pickup needs the tiled HUD and warm status correction')
        hooks.update(SNES_PICKUP_HOOKS)
    if score_shadow_heart_trial:
        if not (heart_pickup and capacity_probe):
            raise GuardError('The score shadow trial requires the heart meter and capacity descriptor')
        hooks[0x519E] = bytes.fromhex('8d020260')
        hooks[0x5558] = bytes.fromhex('208455')
    if queued_heart_trial:
        if not (heart_pickup and capacity_probe) or score_shadow_heart_trial:
            raise GuardError('The dedicated HUD transfer trial requires the heart meter and capacity descriptor')
        hooks[0x8165] = bytes.fromhex('4cb681')
        hooks[0x519E] = bytes.fromhex('8d020260')
    if stage_art_dma and not queued_heart_trial:
        raise GuardError('Stage artwork DMA requires the dedicated centered heart trial')
    for offset, expected in hooks.items():
        if base[offset:offset + len(expected)] != expected:
            raise GuardError(f'Unexpected hook bytes at {offset:06X}')
    if any(base[slice(*CAVE)]):
        raise GuardError('Unexpected occupied cartridge range')

    staging.mkdir(parents=True, exist_ok=False)
    source = Path(__file__).resolve().parent.parent / 'src/snes_healthbar.asm'
    asm = staging / source.name
    target = staging / 'snes_h_candidate.sfc'
    shutil.copyfile(source, asm)
    # Native BG3 palette 7 gives the glyphs a black outline, white rim, gray fill.
    palette = str.maketrans('0123', '0312')
    artwork_palettes = (palette,) * len(HEALTH_DIGITS if native_cape else LABELED_TILES if labeled_meter else ())
    if native_cape:
        tiles = HEALTH_DIGITS
    elif labeled_meter:
        tiles = HEART_TILES if heart_pickup else LABELED_TILES
        strips = [(None,) * 6]
        strips.extend(labeled_strip(hp, normal) for normal in (2, 4) for hp in range(1, normal + 2))
        attributes = {2: 0x2477, 4: 0x3879} if heart_pickup else {}
        mapping = [0 if tile is None else attributes.get(tile, 0x3C75 + tile)
                   for strip in strips for tile in strip]
        if heart_pickup:
            artwork_palettes = (*artwork_palettes[:4], str.maketrans('0123', '0132'))
        (staging / 'snes_labeled_map.bin').write_bytes(struct.pack(f'<{len(mapping)}H', *mapping))
    elif capacity_probe:
        strips = [snes_shared_score_strip(hp, normal)
                  for normal in (2, 4) for hp in range(1, normal + 2)]
        tiles = tuple(dict.fromkeys(tile for strip in strips for tile in strip))
        if len(tiles) > 9:
            raise GuardError('Compact HUD exceeds the verified native tile allocation')
        mapping = [0x3C75 + tiles.index(tile) for strip in strips for tile in strip]
        (staging / 'snes_bar_map.bin').write_bytes(struct.pack(f'<{len(mapping)}H', *mapping))
    else:
        tiles = tuple(TILES[index] for hp in (1, 2, 3) for index in slots(hp, 2))
    artwork_palettes = artwork_palettes or (palette,) * len(tiles)
    art = b''.join(encode_snes(tuple(row.translate(colors) for row in tile))[:16]
                   for tile, colors in zip(tiles, artwork_palettes, strict=True))
    if stage_art_dma and len(art) != 0x50:
        raise GuardError('Unexpected artwork size for the stage DMA transfer')
    art = art.ljust(0x90, b'\x00')
    (staging / 'snes_bar.2bpp').write_bytes(art)
    target.write_bytes(base)
    options = ['--fix-checksum=off']
    if cape_option:
        options.append('-DEnableCapeOption=1')
    if capacity_probe:
        options.append('-DEnableCapacityProbe=1')
    if labeled_meter:
        options.append('-DEnableLabeledMeter=1')
    if warm_status:
        options.append('-DEnableWarmStatusProbe=1')
    if native_cape:
        options.append('-DEnableNativeCapeIconProbe=1')
    if heart_pickup:
        (staging / 'snes_heart_pickup.4bpp').write_bytes(encode_pickup('snes'))
        options.append('-DEnableHeartPickup=1')
    if score_shadow_heart_trial:
        options.append('-DEnableScoreShadowHeartTrial=1')
    if queued_heart_trial:
        options.append('-DEnableQueuedHeartTrial=1')
    if stage_art_dma:
        options.append('-DEnableStageArtDma=1')
    result = subprocess.run([str(asar.resolve()), *options, asm.name, target.name],
                            cwd=staging, capture_output=True, text=True, timeout=30)
    (staging / 'asar.log').write_text(result.stdout + result.stderr, encoding='utf-8')
    if result.returncode:
        raise GuardError(f'Asar failed. See {staging / "asar.log"}')
    built = target.read_bytes()
    ranges = ((CAVE[0], CAVE[1]), *((a, a + len(data)) for a, data in hooks.items()))
    if len(built) != len(base) or any(
        original != changed and not any(start <= i < end for start, end in ranges)
        for i, (original, changed) in enumerate(zip(base, built))
    ):
        raise GuardError('Assembler changed bytes outside the guarded ranges')
    built = finalize(built, platform)
    target.write_bytes(built)
    return {'base': hashes(base), 'private_candidate': hashes(built)}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('rom', type=Path)
    parser.add_argument('asar', type=Path)
    parser.add_argument('staging', type=Path)
    parser.add_argument('--cape-option', action='store_true', help='Enable the private V feature fixture')
    parser.add_argument('--capacity-probe', action='store_true', help='Enable the private compact-capacity fixture')
    parser.add_argument('--labeled-meter', action='store_true', help='Build the top-center HP meter trial')
    parser.add_argument('--warm-status', action='store_true', help='Build the private post-credits status experiment')
    parser.add_argument('--platform', choices=('snes', 'snes-europe'), default='snes')
    parser.add_argument('--native-cape', action='store_true', help='Try the native pickup tiles in spare gameplay OAM')
    parser.add_argument('--heart-pickup', action='store_true', help='Use hearts for the meter and world pickup')
    trial = parser.add_mutually_exclusive_group()
    trial.add_argument('--score-shadow-heart-trial', action='store_true', help='Test meter preparation outside NMI')
    trial.add_argument('--queued-heart-trial', action='store_true',
                       help='Test a centered meter with a dedicated transfer when the native queue is empty')
    parser.add_argument('--stage-art-dma', action='store_true', help='Test short DMA uploads during native stage graphics loading')
    args = parser.parse_args()
    print(json.dumps(assemble(args.rom, args.asar, args.staging, args.cape_option,
                              args.capacity_probe, args.labeled_meter, args.warm_status, args.platform,
                              args.native_cape, args.heart_pickup, args.score_shadow_heart_trial,
                              args.queued_heart_trial, args.stage_art_dma), indent=2))
