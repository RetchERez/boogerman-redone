"""Isolated input-only Genesis title/password calibration on both exact images."""

import argparse
import csv
from pathlib import Path

from retro_driver import Libretro
from verify_inputs import INPUTS, hashes


root = Path(__file__).resolve().parent
tools = root.joinpath('..', '..', '..').resolve() / '2026-12-23/kid-chameleon-masquerade-v1-0-act/work'
try:
    import PIL
except ModuleNotFoundError:
    PIL = None


def run(region, core, symbols, override, attack_probe, ammo_probe, name, candidate=None, trace=False,
        output_dir=None):
    private = root / 'private'
    output = private / f'genesis-password-{region.lower()}-{core}'
    if name:
        output = output.with_name(output.name + '-' + name)
    if attack_probe:
        output = output.with_name(output.name + '-attack')
    if ammo_probe:
        output = output.with_name(output.name + '-ammo')
    if candidate is not None:
        output = output.with_name(output.name + '-candidate')
    if output_dir is not None:
        output = output_dir
    output.mkdir(parents=True, exist_ok=True)
    image = private / f'genesis_{region.lower()}.md'
    expected = next(item[3] for item in INPUTS if item[:2] == ('genesis', region))
    actual = hashes(image.read_bytes())
    assert all(actual[field] == value for field, value in expected.items())
    if candidate is not None:
        image = candidate.resolve()
        print('Candidate identity', hashes(image.read_bytes()))
    library = override or tools / 'tools' / f'{core}_libretro.dll'
    offset = 120 if region == 'USA' else 0
    inputs = {frame: 'Right' for frame in range(940 + offset, 945 + offset)}
    inputs.update({frame: 'Down' for frame in range(1050 + offset, 1055 + offset)})
    if symbols:
        cursor = 1450 + offset
        for index, steps in enumerate(symbols):
            for _ in range(steps):
                inputs.update({cursor + frame: 'Up' for frame in range(4)})
                cursor += 18
            if index + 1 < len(symbols):
                inputs.update({cursor + frame: 'Right' for frame in range(4)})
                cursor += 24
        inputs.update({cursor + 50 + frame: 'Start' for frame in range(4)})
        captures = (1350 + offset, cursor + 36, cursor + 260, cursor + 600)
        if ammo_probe:
            for frame in range(cursor + 625, cursor + 632):
                inputs[frame] = 'Left'
            for start in range(cursor + 665, cursor + 2740, 54):
                inputs.update({start + frame: 'A' for frame in range(6)})
                inputs.update({start + frame: 'C' for frame in range(26, 32)})
            for frame in range(cursor + 2780, cursor + 2840):
                inputs[frame] = ('Right', 'B') if (frame - cursor - 2780) % 35 < 8 else 'Right'
            captures += (cursor + 700, cursor + 1800, cursor + 2740, cursor + 2845, cursor + 3060)
        elif attack_probe:
            for frame in range(cursor + 625, cursor + 669):
                inputs[frame] = 'Right'
            for start in range(cursor + 690, cursor + 1400, 30):
                inputs.update({start + frame: 'A' for frame in range(5)})
            captures += (cursor + 680, cursor + 850, cursor + 1150, cursor + 1450)
    else:
        captures = (920, 1020, 1350, *range(1505, 2000, 50))
        for frame in range(1490, 1941, 50):
            inputs.update({frame + offset: 'Up' for offset in range(4)})
    snapshots = []
    samples = []
    with Libretro(library, image, output) as game:
        for frame in range(max(captures) + 1):
            keys = inputs.get(frame, ())
            if isinstance(keys, str):
                keys = (keys,)
            game.run(1, *keys, capture=bool(PIL and frame in captures))
            if trace and frame >= captures[2]:
                ram = game.ram()
                words = [int.from_bytes(ram[offset:offset + 2], 'little')
                         for offset in (0x0254, 0x1A3E, 0x0248, 0x1A96)]
                samples.append((frame, *words, ram[0x023D], ram[0x023F], '+'.join(keys)))
            if frame in captures:
                if PIL:
                    game.image().save(output / f'frame-{frame}.png')
                ram = game.ram()
                snapshots.append((frame, int.from_bytes(ram[0x0254:0x0256], 'little'),
                                  int.from_bytes(ram[0x1A3E:0x1A40], 'little')))
                (output / f'frame-{frame}.ram').write_bytes(ram)
                print(region, frame, 'level', ram[0x0254:0x0256].hex(),
                      'player', ram[0x1A3E:0x1A40].hex(), 'boss', ram[0x1A96:0x1A98].hex(),
                      'mucus', ram[0x023D], 'gas', ram[0x023F])
    if trace:
        with (output / 'encounter.csv').open('w', newline='') as stream:
            writer = csv.writer(stream)
            writer.writerow(('frame', 'level', 'hp', 'recovery', 'boss_slot_hp', 'mucus', 'gas', 'input'))
            writer.writerows(samples)
    return snapshots


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('region', choices=('USA', 'Europe'))
    parser.add_argument('--core', choices=('genesis_plus_gx', 'blastem'), default='genesis_plus_gx')
    parser.add_argument('--symbols', nargs=4, type=int, choices=range(10))
    parser.add_argument('--core-path', type=Path)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--attack-probe', action='store_true')
    mode.add_argument('--ammo-probe', action='store_true')
    parser.add_argument('--boss', choices=('hickboy', 'revolta', 'flyboy', 'deodor-ant', 'boogermeister'))
    parser.add_argument('--candidate', type=Path)
    parser.add_argument('--trace', action='store_true', help='Record per-frame private encounter samples')
    parser.add_argument('--output', type=Path, help='Write a separate private encounter report')
    args = parser.parse_args()
    if (args.attack_probe or args.ammo_probe) and args.symbols != [3, 2, 7, 4]:
        parser.error('The recorded attack input applies only to the Deodor Ant password')
    run(args.region, args.core, args.symbols, args.core_path, args.attack_probe, args.ammo_probe,
        args.boss, args.candidate, args.trace, args.output)
