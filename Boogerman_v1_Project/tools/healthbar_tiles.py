"""Encode original 8x8 health-bar art for the native 4 bpp tile formats.

Indices are logical colors. Hardware palette allocation is platform-specific.
0 is transparent, 1 is the dark outline, 2 is the light edge and 3 is the fill.
"""

from pathlib import Path
import argparse


CAPE_EMPTY = (
    '00000000',
    '00022000',
    '00211200',
    '02100120',
    '02100020',
    '02111020',
    '00222200',
    '00000000',
)
CAPE_FULL = (
    '00000000',
    '00022000',
    '00233200',
    '02333320',
    '02333320',
    '02333320',
    '00222200',
    '00000000',
)
BONUS_EMPTY = (
    '00000000',
    '00202000',
    '00021000',
    '02211220',
    '02100120',
    '02111020',
    '00222200',
    '00000000',
)
BONUS_FULL = (
    '00000000',
    '00202000',
    '00023000',
    '02233220',
    '02333320',
    '02333320',
    '00222200',
    '00000000',
)
TILES = (CAPE_EMPTY, CAPE_FULL, BONUS_EMPTY, BONUS_FULL)
COMPACT_CAPE_EMPTY = ('0000', '0220', '0210', '2102', '2102', '2112', '0220', '0000')
COMPACT_CAPE_FULL = ('0000', '0220', '0230', '2332', '2332', '2332', '0220', '0000')
COMPACT_BONUS_EMPTY = ('0000', '2002', '0220', '2102', '2112', '2112', '0220', '0000')
COMPACT_BONUS_FULL = ('0000', '2002', '0220', '2332', '2332', '2332', '0220', '0000')
COMPACT_TILES = (COMPACT_CAPE_EMPTY, COMPACT_CAPE_FULL, COMPACT_BONUS_EMPTY, COMPACT_BONUS_FULL)

HP_LABEL = ('00000000', '11111111', '12121221', '12121212', '12221221', '12121211', '12121211', '11111111')
HP_EMPTY = ('00000000', '11111111', '11221111', '11212111', '11211211', '12111121', '12222221', '11111111')
HP_FULL = ('00000000', '11111111', '11221111', '11232111', '11233211', '12333321', '12222221', '11111111')
HP_BONUS_EMPTY = ('00000000', '11111121', '11221222', '11212121', '11211211', '12111121', '12222221', '11111111')
HP_BONUS_FULL = ('00000000', '11111121', '11221222', '11212121', '11233211', '12333321', '12222221', '11111111')
LABELED_TILES = (HP_LABEL, HP_EMPTY, HP_FULL, HP_BONUS_EMPTY, HP_BONUS_FULL)


DIGIT_MASKS = ('010110010010111', '111001111100111', '111001111001111',
               '101101111001001', '111100111001111')


def health_digit(mask, sparkle=False):
    pixels = [['0'] * 8 for _ in range(8)]
    for index, bit in enumerate(mask):
        if bit == '1':
            y, x = divmod(index, 3)
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    pixels[y + 2 + dy][x + 1 + dx] = '1'
    for index, bit in enumerate(mask):
        if bit == '1':
            y, x = divmod(index, 3)
            pixels[y + 2][x + 1] = '2'
    if sparkle:
        pixels[1][6] = pixels[3][6] = '3'
        pixels[2][5:8] = '333'
    return tuple(''.join(row) for row in pixels)


HEALTH_DIGITS = (*map(health_digit, DIGIT_MASKS[:4]), health_digit(DIGIT_MASKS[4], True),
                 health_digit(DIGIT_MASKS[2], True))

BLANK = ('00000000',) * 8
HEART = ('01101100', '12313310', '13333310', '13333310',
         '01333100', '00131000', '00010000', '00000000')
BONUS_HEART = (*HEART[:1], '12313312', *HEART[2:])
HEART_TILES = (BLANK, BLANK, HEART, BLANK, BONUS_HEART)
LARGE_HEART = (
    '03303300',
    '32333230',
    '33333330',
    '33333330',
    '13333310',
    '01333100',
    '00131000',
    '00030000',
)
LARGE_HEART_TILES = (BLANK, BLANK, LARGE_HEART, BLANK, LARGE_HEART)


def encode_genesis(tile):
    return b''.join(bytes.fromhex(row) for row in tile)


def encode_snes(tile):
    def plane(row, bit):
        return sum((int(color, 16) >> bit & 1) << (7 - x)
                   for x, color in enumerate(row))

    return bytes(plane(row, bit) for pair in ((0, 1), (2, 3))
                 for row in tile for bit in pair)


def slots(health, normal):
    """Tile indices for a validated 2+1 or 4+1 gameplay health state."""
    if normal not in (2, 4) or not 0 <= health <= normal + 1:
        raise ValueError('Invalid health or capacity')
    normal_slots = tuple(int(index < health) for index in range(normal))
    return (*normal_slots, 3 if health > normal else 2)


def snes_score_strip(health, normal):
    """24x8 probe art for the space right of the native score."""
    icons = [COMPACT_TILES[index] for index in slots(health, normal)]
    # Separate the earned bonus slot from the normal slots and center the three-icon mode.
    rows = []
    for y in range(8):
        normal_pixels = ''.join(icon[y] for icon in icons[:-1])
        row = normal_pixels + '00' + icons[-1][y]
        rows.append(row.center(24, '0'))
    return tuple(tuple(row[x:x + 8] for row in rows) for x in (0, 8, 16))


def snes_shared_score_strip(health, normal):
    """Place a compact 2+1 or 4+1 count within the same three screen cells."""
    indices = slots(health, normal)
    glyph = [COMPACT_TILES[index] for index in indices]
    blank = ('00000000',) * 8
    first = tuple(a + b for a, b in zip(glyph[0], glyph[1]))
    bonus = tuple('00' + row + '00' for row in glyph[-1])
    if normal == 2:
        return first, bonus, blank
    second = tuple(a + b for a, b in zip(glyph[2], glyph[3]))
    return first, second, bonus


def labeled_strip(health, normal):
    """Index the HP label, normal capes, and the marked bonus cape."""
    normal_slots = tuple(2 if hp < health else 1 for hp in range(normal))
    bonus = 4 if health > normal else 3
    if normal == 2:
        return None, 0, *normal_slots, bonus, None
    return 0, *normal_slots, bonus


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('platform', choices=('genesis', 'snes'))
    parser.add_argument('output', type=Path)
    parser.add_argument('--labeled-meter', action='store_true')
    parser.add_argument('--native-cape-count', action='store_true')
    hearts = parser.add_mutually_exclusive_group()
    hearts.add_argument('--heart-meter', action='store_true')
    hearts.add_argument('--large-heart-meter', action='store_true')
    args = parser.parse_args()
    encode = encode_genesis if args.platform == 'genesis' else encode_snes
    if (args.heart_meter or args.large_heart_meter) and args.platform == 'genesis':
        colors = ('0FDE', '0FDE', '0FBC', '0FDE', '0FDA')
        glyphs = LARGE_HEART_TILES if args.large_heart_meter else HEART_TILES
        tiles = tuple(tuple(row.translate(str.maketrans('0123', color)) for row in tile)
                      for tile, color in zip(glyphs, colors, strict=True))
    elif args.native_cape_count:
        palette = str.maketrans('0123', '0FDA') if args.platform == 'genesis' else str.maketrans('0123', '0312')
        tiles = tuple(tuple(row.translate(palette) for row in tile) for tile in HEALTH_DIGITS)
    elif args.labeled_meter:
        palette = str.maketrans('0123', '0FDE') if args.platform == 'genesis' else str.maketrans('0123', '0312')
        tiles = tuple(tuple(row.translate(palette) for row in tile) for tile in LABELED_TILES)
    else:
        tiles = TILES
    with args.output.open('xb') as out:
        out.write(b''.join(encode(tile) for tile in tiles))


if __name__ == '__main__':
    main()
