"""Build private, art-only trials for the Redone health meter."""

import argparse
from pathlib import Path
import struct
import sys

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / 'Boogerman_v1_Project/tools'))
from build_patches import finalize, hashes
from healthbar_tiles import HEART_TILES, HP_LABEL, encode_genesis, encode_snes


# A narrow collar leads into a flared, scalloped cape hem.
EMPTY = ('00000000', '11222111', '11211211', '11211121',
         '12111121', '12122121', '12211221', '11111111')
FULL = ('00000000', '11222111', '11233211', '11233321',
        '12333321', '12322321', '12211221', '11111111')
BONUS_EMPTY = ('00000000', '11222121', '11211222', '11211121',
               '12111121', '12122121', '12211221', '11111111')
BONUS_FULL = ('00000000', '11222121', '11233222', '11233321',
              '12333321', '12322321', '12211221', '11111111')
TILES = (HP_LABEL, EMPTY, FULL, BONUS_EMPTY, BONUS_FULL)


def encode_tiles(tiles, encoder, mappings, size):
    return b''.join(encoder(tuple(row.translate(str.maketrans('0123', colors))
                                  for row in tile))[:size]
                    for tile, colors in zip(tiles, mappings, strict=True))


def replace_unique(image, before, after):
    if image.count(before) != 1 or len(before) != len(after):
        raise ValueError('Expected one matching, fixed-size art block')
    return image.replace(before, after, 1)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--hearts', action='store_true')
    args = parser.parse_args()
    private = ROOT / 'private'
    destination = private / ('heart-hud-probe' if args.hearts else 'color-cape-probe')
    destination.mkdir(exist_ok=True)
    genesis_art = (private / 'genesis-cape-meter/genesis_hp_meter.4bpp').read_bytes()
    tiles = HEART_TILES if args.hearts else TILES
    genesis_colors = ('0FDE', '0FDE', '0FBC', '0FDE', '0FDA') if args.hearts else (
        '0FDE', '0FDE', '0FDC', '0FDE', '0FDA')
    snes_assets = private / 'snes-warm-status-trial'
    snes_art = (snes_assets / 'snes_bar.2bpp').read_bytes()
    snes_map = (snes_assets / 'snes_labeled_map.bin').read_bytes()
    colored_map = b''.join(struct.pack('<H', {0x3C77: 0x2477, 0x3C79: 0x3879}.get(value, value))
                           for value, in struct.iter_unpack('<H', snes_map))
    snes_colors = ('0312', '0312', '0312', '0312', '0132')
    builds = (
        ('genesis', 'cape-meter-grouped-sat-probe/genesis/HR.md', '4D235D9B'),
        ('genesis-europe', 'cape-meter-grouped-sat-probe/genesis-europe/HR.md', '68E78532'),
        ('snes', 'cape-meter-warm-status-probe/snes/HR.sfc', 'EC749904'),
        ('snes-europe', 'native-cape-icon/snes-europe/HR.sfc', 'B7C58EE0'),
    )
    for platform, filename, crc in builds:
        original = (private / filename).read_bytes()
        if hashes(original)['crc32'] != crc:
            raise ValueError(f'Unexpected private Main candidate for {platform}')
        if platform.startswith('snes'):
            art = encode_tiles(tiles, encode_snes, snes_colors, 16).ljust(len(snes_art), b'\0')
            target = replace_unique(original, snes_art, art)
            target = replace_unique(target, snes_map, colored_map)
        else:
            art = encode_tiles(tiles, encode_genesis, genesis_colors, 32)
            target = replace_unique(original, genesis_art, art)
        result = finalize(target, platform)
        path = destination / (platform + Path(filename).suffix)
        path.write_bytes(result)
        print(platform, hashes(result)['crc32'])


if __name__ == '__main__':
    main()
