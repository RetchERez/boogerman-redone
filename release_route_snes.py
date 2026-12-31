"""Record controller-only SNES progression trials from a cold boot."""

import argparse
import csv
from itertools import product
import json
from pathlib import Path

from search_snes_cape_route import boot, load_game, snapshot


def word(ram, address):
    return int.from_bytes(ram[address:address + 2], 'little')


def play(game, ram, writer, period, hold, phase, fire, frames, overrides):
    for frame in range(frames):
        keys = ['Right']
        if (frame + phase) % period < hold:
            keys.append('B')
        if fire and frame % 27 < 7:
            keys.append('Y')
        if frame in overrides:
            keys = overrides[frame]
        game.run(1, *keys, capture=False)
        x, y, hp, mode, lives, plungers, stage_data = (
            word(ram, address) for address in (0x0CC8, 0x0CF0, 0x0EF8, 0x12FE, 0x0216, 0x021A, 0x12FC))
        writer.writerow((frame + 1, '+'.join(keys), x, y, hp, mode, lives, plungers, stage_data,
                         word(ram, 0x0274), word(ram, 0x0276), word(ram, 0x0388)))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('core', type=Path)
    parser.add_argument('image', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--frames', type=int, default=1900)
    parser.add_argument('--trial', nargs=4, type=int, metavar=('PERIOD', 'HOLD', 'PHASE', 'FIRE'))
    parser.add_argument('--splice', action='append', nargs=2, default=[], metavar=('FRAME', 'INPUT_FILE'))
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    game, ram = load_game(args.core, args.image, args.output)
    overrides = {}
    for start, path in args.splice:
        frame = int(start)
        for frames, controls in json.loads(Path(path).read_text(encoding='utf-8')):
            for offset in range(frames):
                index = frame + offset
                if index in overrides:
                    raise ValueError('Overlapping input segments')
                overrides[index] = controls
            frame += frames
    configurations = [tuple(args.trial)] if args.trial else product((28, 36, 44), (9, 14), (0, 9, 18), (1,))
    with game:
        for frame in range(1540):
            game.run(1, *boot(frame), capture=False)
        if word(ram, 0x0EF8) not in (2, 4):
            raise RuntimeError('Cold boot did not reach the first stage')
        initial, size = snapshot(game)
        for settings in configurations:
            if not game.core.retro_unserialize(initial, size):
                raise RuntimeError('Could not return to the input-generated first entry')
            output = args.output / ('-'.join(map(str, settings)) + '.csv')
            with output.open('w', newline='', encoding='utf-8') as stream:
                writer = csv.writer(stream)
                writer.writerow(('frame', 'input', 'x', 'y', 'hp', 'mode', 'lives', 'plungers', 'stage_data',
                                 'game_updates', 'nmi_updates', 'sprite_queue_index'))
                play(game, ram, writer, *settings, args.frames, overrides)
            game.run(1, capture=True)
            game.image().save(output.with_suffix('.png'))
            with output.open(newline='', encoding='utf-8') as stream:
                rows = list(csv.DictReader(stream))
            print(settings, 'max X', max(int(row['x']) for row in rows if int(row['x']) < 0x8000),
                  'mode', sorted({row['mode'] for row in rows}),
                  'stage data', sorted({row['stage_data'] for row in rows}), flush=True)


if __name__ == '__main__':
    main()
