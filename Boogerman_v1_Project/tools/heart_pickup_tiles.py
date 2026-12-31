"""Encode Redone's original world-heart art for the two native tile layouts."""

import argparse
from pathlib import Path

from healthbar_tiles import encode_genesis, encode_snes


HEART_24 = (
    '.....#####.....#####....',
    '...##rrrrs##.##rrrrs##..',
    '..#rrhhhrrs#.#rrrrrsss#.',
    '..#rhgghrrrs#rrrrrrrss#.',
    '.#rrhhrrrrrrrrrrrrrrrss#',
    '.#rhrrrrrrrrrrrrrrrrrss#',
    '.#rrrrrrrrrrrrrrrrrrrss#',
    '.#rrrrrrrrrrrrrrrrrrrss#',
    '.#rrrrrrrrrrrrrrrrrrrss#',
    '.#rrrrrrrrrrrrrrrrrrrss#',
    '..#rrrrrrrrrrrrrrrrrss#.',
    '..#rrrrrrrrrrrrrrrrrss#.',
    '...#rrrrrrrrrrrrrrrss#..',
    '...#rrrrrrrrrrrrrrrss#..',
    '...#rrrrrrrrrrrrrrrss#..',
    '....#rrrrrrrrrrrrrss#...',
    '.....#rrrrrrrrrrrss#....',
    '......#rrrrrrrrrss#.....',
    '.......#rrrrrrrss#......',
    '........#rrrrrss#.......',
    '.........#rrrss#........',
    '..........#rss#.........',
    '...........#s#..........',
    '............#...........',
)

HEART_16 = (
    '....##.....##...',
    '..##rr#...#rs##.',
    '.#rhhrs#.#rrrrs#',
    '.#rhgrrs#rrrrrs#',
    '.#rhrrrrrrrrrrs#',
    '.#rrrrrrrrrrrrs#',
    '.#rrrrrrrrrrrrs#',
    '.#rrrrrrrrrrrrs#',
    '..#rrrrrrrrrrs#.',
    '..#rrrrrrrrrrs#.',
    '...#rrrrrrrrs#..',
    '....#rrrrrrs#...',
    '.....#rrrrs#....',
    '......#rrs#.....',
    '.......#s#......',
    '........#.......',
)

HEART_8 = (
    '.##..##.',
    '#hr##rr#',
    '#hhrrrr#',
    '#rrrrrr#',
    '.#rrrr#.',
    '..#rr#..',
    '...##...',
    '...#....',
)


def encode_pickup(platform):
    # Shared native palette roles, independent of the player's cape-color cycle.
    colors = str.maketrans('.#srhg', '0F3CB7')
    if platform == 'genesis':
        grid = HEART_24
        layout = [(x, y) for x in range(0, 24, 8) for y in range(0, 24, 8)]
        encoder = encode_genesis
    elif platform == 'snes':
        grid = HEART_16
        layout = [(x, y) for y in range(0, 16, 8) for x in range(0, 16, 8)]
        encoder = encode_snes
    else:
        raise ValueError('Unknown pickup target')
    if any(len(row) != len(grid) for row in grid):
        raise ValueError('Pickup art must fill a square tile grid')
    large = b''.join(encoder(tuple(row[x:x + 8].translate(colors) for row in grid[y:y + 8]))
                     for x, y in layout)
    if platform == 'snes':
        return large + encode_snes(tuple(row.translate(colors) for row in HEART_8))
    return large


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('platform', choices=('genesis', 'snes'))
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    with args.output.open('xb') as stream:
        stream.write(encode_pickup(args.platform))
