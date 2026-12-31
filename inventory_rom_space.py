"""Report uniform ROM ranges as research leads, never as verified free space."""

from pathlib import Path
import re


private = Path(__file__).parent / 'private'
for name in ('genesis_usa.md', 'genesis_europe.md', 'snes_usa.sfc'):
    data = (private / name).read_bytes()
    runs = [(match.start(), match.end(), match[0][0])
            for match in re.finditer(rb'\x00{96,}|\xff{96,}', data)]
    print(name, len(runs), 'uniform runs of at least 96 bytes')
    for start, end, value in sorted(runs, key=lambda run: run[1] - run[0], reverse=True)[:18]:
        print(f'{start:06X}..{end:06X} length={end - start} value={value:02X}')
