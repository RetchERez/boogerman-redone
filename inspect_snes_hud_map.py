"""Read verified clean SNES VRAM captures for the new meter's native tile cells."""

from pathlib import Path
import struct


root = Path(__file__).resolve().parent / 'private'
for name in ('snes-mesen-unpaused', 'snes-mesen-toggle-y', 'snes-cape-actors'):
    capture = root / name / 'frame-1950.vram'
    if not capture.is_file():
        continue
    wram = capture.with_suffix('.wram').read_bytes()
    base = int.from_bytes(wram[0x1309:0x130B], 'little')
    vram = capture.read_bytes()
    print(name, f'BG3 word base {base:04X}')
    for row in range(5):
        words = struct.unpack_from('<32H', vram, 2 * (base + 32 * row))
        print(row, ' '.join(f'{word:04X}' for word in words))
