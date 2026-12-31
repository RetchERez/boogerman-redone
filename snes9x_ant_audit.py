"""Replay the observed SNES Deodor Ant password and shot route in Snes9x."""

import argparse
import csv
import ctypes as c
from hashlib import sha256
from pathlib import Path

from retro_driver import Libretro
from run_baselines import SNES_PASSWORDS, root
from verify_inputs import verify_identity


def run(core, image, output):
    output.mkdir(parents=True, exist_ok=True)
    inputs = {}
    cursor = 1400
    for index, steps in enumerate(SNES_PASSWORDS['deodor-ant']):
        for _ in range(steps):
            inputs[cursor] = 'Up'
            cursor += 14
        if index < 2:
            inputs[cursor] = 'Right'
            cursor += 24
    submit = cursor + 45
    inputs[submit] = 'Start'
    fields = (0x0EF8, 0x0EFA, 0x0238, 0x0224, 0x0226)
    samples = []
    with Libretro(core, image, output) as game:
        game.buttons['Y'] = 1
        size = game.core.retro_get_memory_size(2)
        memory = game.core.retro_get_memory_data(2)
        if size != 0x20000 or not memory:
            raise RuntimeError('Expected the SNES 128 KiB work RAM')
        ram = (c.c_ubyte * size).from_address(memory)
        for frame in range(submit + 1100):
            keys = {inputs[frame - offset] for offset in range(5) if frame - offset in inputs}
            if 930 <= frame < 945 or submit + 510 <= frame < submit + 534:
                keys.add('Right')
            if 1050 <= frame < 1065:
                keys.add('Down')
            if frame >= submit + 545 and (frame - submit - 545) % 28 < 5:
                keys.add('Y')
            game.run(1, *sorted(keys), capture=False)
            if frame >= submit:
                values = tuple(int.from_bytes(ram[address:address + 2], 'little') for address in fields)
                samples.append((frame + 1, *values))
    with (output / 'encounter.csv').open('w', newline='') as stream:
        writer = csv.writer(stream)
        writer.writerow(('frame', 'player_hp', 'boss_hp', 'recovery', 'mucus', 'gas'))
        writer.writerows(samples)
    return samples


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('core', type=Path)
    args = parser.parse_args()
    clean = root / 'private/snes_usa.sfc'
    candidate = root / 'private/snes-h-review/snes_h_candidate.sfc'
    verify_identity(clean.read_bytes(), 'snes')
    if sha256(candidate.read_bytes()).hexdigest() != '6b6134e103d45e6384a8906e5e620dbe8bfb870fcf2d8bef9dc99fde491209b9':
        raise ValueError('Expected the packaged SNES development candidate')
    output = root / 'private/snes9x-deodor-ant-audit'
    stock, modified = (run(args.core, image, output / name)
                       for name, image in (('clean', clean), ('healthbar', candidate)))
    for name, samples in (('clean', stock), ('healthbar', modified)):
        accepted = [(before, after) for before, after in zip(samples, samples[1:])
                    if before[2] == 16 and after[2] == 15 and before[1] in (1, 2)]
        if not accepted:
            raise RuntimeError(f'{name} missed the live Deodor Ant shot fixture')
        print(name, 'accepted shot samples', accepted[:3])
    differs = [a[0] for a, b in zip(stock, modified, strict=True) if a != b]
    print('Compared', len(stock), 'frames. Differing frames:', len(differs), differs[:10])


if __name__ == '__main__':
    main()
