"""Exercise private Genesis USA SRAM-only and H+SRAM power-on load routes."""

import argparse
import ctypes as c
from pathlib import Path

from retro_driver import Libretro


def replay(core, image, scratch, enter_password, prior_sram=None, entry_hp=2):
    events = {}
    for tick, button in ((1060, 'Right'), (1170, 'Down')):
        for delta in range(5):
            events[tick + delta] = button
    cursor = 1570
    if enter_password:
        for i, count in enumerate((3, 2, 7, 4)):
            for _ in range(count):
                for delta in range(4):
                    events[cursor + delta] = 'Up'
                cursor += 18
            if i < 3:
                for delta in range(4):
                    events[cursor + delta] = 'Right'
                cursor += 24
    for delta in range(4):
        events[cursor + 50 + delta] = 'Start'

    with Libretro(core, image, scratch) as game:
        length = game.core.retro_get_memory_size(0)
        pointer = game.core.retro_get_memory_data(0)
        if not (0 < length <= 0x10000 and pointer):
            raise RuntimeError(f'{image.name}: emulator exposed no cartridge save RAM')
        if prior_sram is not None:
            if len(prior_sram) != length:
                raise RuntimeError('Save RAM size changed between launches')
            c.memmove(pointer, prior_sram, length)
        initial = c.string_at(pointer, length)
        last = None
        for frame in range(cursor + 700):
            game.run(1, *((events[frame],) if frame in events else ()), capture=False)
            ram = game.ram()
            level = int.from_bytes(ram[0x0254:0x0256], 'little')
            hp = int.from_bytes(ram[0x1A3E:0x1A40], 'little')
            if level != last:
                print(f'{image.name} frame {frame + 1} level {level}')
                last = level
            if level == 8 and hp == entry_hp:
                game.run(60, capture=False)
                saved = c.string_at(pointer, length)
                print(f'{image.name} entered Deodor Ant with {entry_hp} HP, '
                      f'{sum(a != b for a, b in zip(saved, initial))} SRAM bytes changed')
                return initial, saved
        raise RuntimeError(f'{image.name} did not load the expected boss')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('core', type=Path)
    parser.add_argument('image', type=Path)
    parser.add_argument('scratch', type=Path)
    parser.add_argument('--entry-hp', type=int, choices=(2, 4), default=2)
    args = parser.parse_args()
    args.scratch.mkdir(parents=True, exist_ok=True)
    initial, saved = replay(args.core, args.image, args.scratch, True, entry_hp=args.entry_hp)
    if initial == saved:
        raise RuntimeError('No SRAM write was observed during password entry and arena boot')
    replay(args.core, args.image, args.scratch, False, saved, entry_hp=args.entry_hp)
