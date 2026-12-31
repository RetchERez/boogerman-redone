"""Replay the verified TASVideos controller recording against private Genesis ROMs."""

import argparse
import csv
from hashlib import sha256
from pathlib import Path

from retro_driver import Libretro
from run_baselines import genesis_tools, root
from verify_inputs import INPUTS, hashes


BUTTONS = ('Up', 'Down', 'Left', 'Right', 'A', 'B', 'C', 'Start')
REPLAY_SHA = '0e5758f9ba097d8c69e7022b68d4fce8e63a9f4114df2cd9a6e833c5b15197bd'


def movie(path):
    data = path.read_bytes()
    if sha256(data).hexdigest() != REPLAY_SHA or data[:16] != b'Gens Movie TESTA':
        raise ValueError('Unexpected TASVideos publication 2526M input file')
    if data[22] & 0xE0 or len(data) != 64 + 72746 * 3:
        raise ValueError('Expected a from-power-on NTSC two-controller input log')
    if any(value != 0xFF for value in data[65::3] + data[66::3]):
        raise ValueError('This runner requires neutral player two and no extra buttons')
    return data[64::3]


def play(library, image, sequence, output, frame_limit, lead_in):
    output.parent.mkdir(parents=True, exist_ok=True)
    scratch = output.with_suffix('')
    scratch.mkdir(exist_ok=True)
    with Libretro(library, image, scratch) as game, output.open('w', newline='') as stream:
        writer = csv.writer(stream)
        writer.writerow(('frame', 'level', 'hp', 'tries', 'recovery', 'mucus', 'gas', 'input'))
        previous = None
        transitions = []
        for frame, controls in enumerate(sequence[:frame_limit], 1):
            if frame < lead_in:
                controls = 0xFF
            keys = tuple(key for bit, key in enumerate(BUTTONS) if not controls & (1 << bit))
            game.run(1, *keys, capture=False)
            ram = game.ram()
            level = int.from_bytes(ram[0x0254:0x0256], 'little')
            hp = int.from_bytes(ram[0x1A3E:0x1A40], 'little')
            tries = ram[0x022F]
            recovery = int.from_bytes(ram[0x0248:0x024A], 'little')
            writer.writerow((frame, level, hp, tries, recovery, ram[0x023D], ram[0x023F], '+'.join(keys)))
            if level != previous:
                transitions.append((frame, level))
                previous = level
        print(game.identity, 'transitions:', transitions[:100])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('region', choices=('USA', 'Europe'))
    parser.add_argument('--core', choices=('blastem', 'genesis_plus_gx'), default='genesis_plus_gx')
    parser.add_argument('--core-path', type=Path)
    parser.add_argument('--candidate', type=Path)
    parser.add_argument('--frames', type=int, default=72746)
    parser.add_argument('--ignore-before', type=int, default=0)
    parser.add_argument('--tag', default='original-timing')
    args = parser.parse_args()
    if args.region == 'Europe':
        parser.error('The USA NTSC movie is not a valid PAL campaign recording')
    base = root / 'private' / f'genesis_{args.region.lower()}.md'
    expected = next(record[3] for record in INPUTS if record[:2] == ('genesis', args.region))
    if any(hashes(base.read_bytes())[field] != value for field, value in expected.items()):
        raise ValueError('The exact NTSC base is required')
    recordings = root / 'private/campaign-inputs'
    sequence = movie(recordings / 'axand-boogerman-2526M.gmv')
    selected = args.candidate or base
    library = args.core_path or genesis_tools / 'tools' / f'{args.core}_libretro.dll'
    target = hashes(selected.read_bytes())['crc32']
    output = recordings / f'{args.core}-{target}-{args.tag}.csv'
    play(library, selected, sequence, output, args.frames, args.ignore_before)


if __name__ == '__main__':
    main()
