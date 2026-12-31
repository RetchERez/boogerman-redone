"""Find a first-stage cape route using only controller input on Snes9x."""

import argparse
from concurrent.futures import ProcessPoolExecutor
import ctypes as c
import itertools
import json
from multiprocessing import get_context
from pathlib import Path

from retro_driver import Libretro
from verify_inputs import verify_identity


ROOT = Path(__file__).resolve().parent / 'private'
BOOT_FRAMES = 1540
ROUTE_FRAMES = 480


def boot(frame):
    keys = []
    if 690 <= frame < 1000:
        if frame < 720:
            keys.append('Left')
        if frame % 60 < 3:
            keys.append('Start')
        if 25 <= frame % 60 < 28:
            keys.append('B')
        if 45 <= frame % 60 < 48:
            keys.append('Down')
    elif 1000 <= frame < 1340:
        if frame % 68 < 3:
            keys.append('Start')
        if 30 <= frame % 68 < 33:
            keys.append('B')
    return keys


def route(frame, run_limit, first_jump, jump_period, fire, climb,
          step_at=0, step_for=0, step_direction=0, look_up=False):
    keys = []
    if frame < run_limit:
        keys.append('Right')
    elif step_at <= frame < step_at + step_for:
        keys.append('Left' if step_direction < 0 else 'Right')
    if frame >= first_jump and (frame - first_jump) % jump_period < 11:
        keys.append('B')
    if climb and frame >= first_jump:
        keys.append('Up')
    if look_up and frame >= first_jump:
        keys.append('L')
    if fire and frame % 27 < 5:
        keys.append('Y')
    return keys


def load_game(core, image, folder):
    game = Libretro(core, image, folder)
    game.buttons.update(B=0, Y=1, L=10)
    if game.core.retro_get_memory_size(2) != 0x20000:
        raise RuntimeError('Expected SNES work RAM')
    address = game.core.retro_get_memory_data(2)
    return game, (c.c_ubyte * 0x20000).from_address(address)


def hp(ram):
    return int.from_bytes(ram[0x0EF8:0x0EFA], 'little')


def snapshot(game):
    core = game.core
    core.retro_serialize_size.restype = c.c_size_t
    core.retro_serialize.argtypes = (c.c_void_p, c.c_size_t)
    core.retro_serialize.restype = c.c_bool
    core.retro_unserialize.argtypes = (c.c_void_p, c.c_size_t)
    core.retro_unserialize.restype = c.c_bool
    size = core.retro_serialize_size()
    memory = c.create_string_buffer(size)
    if not core.retro_serialize(memory, size):
        raise RuntimeError('Could not snapshot first-stage start')
    return memory, size


def search(task):
    core, image, output, combinations = task
    game, ram = load_game(core, image, output)
    successes = []
    with game:
        for frame in range(BOOT_FRAMES):
            game.run(1, *boot(frame), capture=False)
        if hp(ram) != 2:
            raise RuntimeError('Input did not reach a live original stage with 2 HP')
        memory, size = snapshot(game)
        for settings in combinations:
            if not game.core.retro_unserialize(memory, size):
                raise RuntimeError('Could not reset to the same input-generated state')
            previous = hp(ram)
            for offset in range(ROUTE_FRAMES):
                game.run(1, *route(offset, *settings), capture=False)
                current = hp(ram)
                if 1 <= previous < current <= 3:
                    successes.append((settings, offset, previous, current))
                    break
                if current not in (1, 2):
                    break
                previous = current
    return successes


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('core', type=Path)
    parser.add_argument('--run', nargs=3, type=int, action='append', metavar=('LIMIT', 'JUMP', 'PERIOD'))
    parser.add_argument('--capture-trial', nargs='+', type=int, metavar='TRIAL')
    parser.add_argument('--second-step', action='store_true')
    parser.add_argument('--patched', type=Path, help='Capture from an exact private candidate image')
    args = parser.parse_args()
    image = ROOT / 'snes_usa.sfc'
    verify_identity(image.read_bytes(), 'snes')
    if args.patched and not args.capture_trial:
        parser.error('--patched requires --capture-trial')
    image = args.patched or image
    output = ROOT / 'snes-cape-route-search'
    output.mkdir(exist_ok=True)
    if args.capture_trial:
        if len(args.capture_trial) not in (5, 8, 9):
            parser.error('Use LIMIT JUMP PERIOD FIRE CLIMB and optional STEP_AT LENGTH DIRECTION LOOK_UP')
        prefix = 'patched-trial-' if args.patched else 'trial-'
        output = output / (prefix + '-'.join(map(str, args.capture_trial)))
        output.mkdir(exist_ok=True)
        game, ram = load_game(args.core, image, output)
        with game:
            for frame in range(BOOT_FRAMES):
                game.run(1, *boot(frame), capture=False)
            for offset in range(ROUTE_FRAMES):
                capture = offset % 12 == 0
                game.run(1, *route(offset, *args.capture_trial), capture=capture)
                if capture:
                    pixels, width, height, pitch, fmt = game.video
                    stem = output / f'view-{offset:03d}-{hp(ram)}-{width}-{height}-{pitch}-{fmt}'
                    stem.with_suffix('.raw').write_bytes(pixels)
                    words = tuple(int.from_bytes(ram[at:at + 2], 'little') for at in
                                  (0x0C24, 0x0C76, 0x0CC8, 0x0D1A, 0x0D6C, 0x0DBE, 0x0E10))
                    print(offset, hp(ram), words)
        return
    if args.second_step:
        patterns = [(125, 120, period, True, climb, start, length, direction, True)
                    for period, climb, start, length, direction in itertools.product(
                        (32, 44), (False, True), (156, 172, 192), (4, 8, 12), (-1, 1))]
    elif args.run:
        patterns = [(*preset, fire, climb) for preset in args.run
                    for fire in (False, True) for climb in (False, True)]
    else:
        patterns = list(itertools.product(range(112, 137, 4), range(100, 133, 4),
                                          (28, 44, 60), (True,), (False, True)))
    tasks = [(args.core, image, output, patterns[shard::4]) for shard in range(4)]
    with ProcessPoolExecutor(max_workers=4, mp_context=get_context('spawn')) as pool:
        results = [row for batch in pool.map(search, tasks) for row in batch]
    print(f'Observed {len(results)} positive HP transitions in {len(patterns)} patterns')
    results.sort(key=lambda row: row[1])
    print(results[:15])
    (output / 'positive-routes.json').write_text(json.dumps(results, indent=2), encoding='utf-8')


if __name__ == '__main__':
    main()
