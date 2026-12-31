"""Audit local handoff and dumps without printing content or changing archives."""

import hashlib
import json
from pathlib import Path
import struct
import sys
import zipfile

sys.path.insert(0, str(Path(__file__).parent / 'Boogerman_v1_Project' / 'tools'))
from build_patches import BASES, SIZE, hashes, header_status, verify_identity


DOWNLOADS = Path.home() / 'Downloads'
INPUTS = (
    ('genesis', 'USA', 'Boogerman (U) [!].zip', BASES['genesis']),
    ('genesis', 'Europe', 'Boogerman - A Pick and Flick Adventure (Europe).zip', BASES['genesis-europe']),
    ('snes', 'USA', 'Boogerman - A Pick and Flick Adventure (U).zip', BASES['snes']),
    ('snes', 'Europe', 'Boogerman - A Pick and Flick Adventure (E) [!].zip', BASES['snes-europe']),
)


def header(data, platform):
    status = header_status(data, platform)
    assert status['valid']
    if platform == 'genesis':
        start, end = struct.unpack_from('>II', data, 0x1A0)
        stack, reset = struct.unpack_from('>II', data)
        assert data[0x100:0x104] == b'SEGA' and (start, end) == (0, SIZE - 1)
        assert stack & 1 == 0 and 0xFF0000 <= stack <= 0xFFFFFF
        assert reset & 1 == 0 and 0x200 <= reset <= end
        status.update(system=data[0x100:0x110].decode('ascii').strip(),
                      region=data[0x1F0:0x200].decode('ascii').strip(),
                      rom_start=f'{start:06X}', rom_end=f'{end:06X}',
                      initial_sp=f'{stack:08X}', reset=f'{reset:06X}')
    else:
        reset = struct.unpack_from('<H', data, 0xFFFC)[0]
        mode, cart_type, rom_size, ram_size, destination = data[0xFFD5:0xFFDA]
        assert mode == 0x31 and 0x8000 <= reset < 0xFFC0
        status.update(title=data[0xFFC0:0xFFD5].decode('ascii').strip(),
                      map_mode=f'{mode:02X}', cart_type=f'{cart_type:02X}',
                      rom_size_code=f'{rom_size:02X}', ram_size_code=f'{ram_size:02X}',
                      destination=f'{destination:02X}', reset=f'00:{reset:04X}',
                      lo_rom_candidate_map_byte=f'{data[0x7FD5]:02X}')
    return status


def main():
    root = Path(__file__).parent / 'Boogerman_v1_Handoff'
    hash_list = (root / 'SHA256SUMS.txt').read_text().splitlines()
    for line in hash_list:
        digest, name = line.split(maxsplit=1)
        assert hashlib.sha256((root / name).read_bytes()).hexdigest() == digest, name
    assert (root / 'docs/Boogerman_v1.0_Master_Design.md').read_bytes() == (
        DOWNLOADS / 'Boogerman_v1.0_Master_Design.md').read_bytes()
    print(f'Handoff checksum entries verified: {len(hash_list)}; master designs match')
    for platform, region, filename, expected in INPUTS:
        with zipfile.ZipFile(DOWNLOADS / filename) as archive:
            member, = (entry for entry in archive.infolist() if not entry.is_dir())
            raw = archive.read(member)
        prefix = len(raw) - SIZE
        assert prefix in (0, 512) and (platform == 'snes' or not prefix)
        image = raw[prefix:]
        identity = hashes(image)
        assert all(identity[key] == value for key, value in expected.items())
        verify_identity(image, platform if region == 'USA' else f'{platform}-europe')
        print(json.dumps(dict(platform=platform, region=region, member_hashes=hashes(raw),
                              copier_prefix_bytes=prefix, canonical_hashes=identity,
                              header=header(image, platform)), sort_keys=True))
        if '--stage' in sys.argv:
            private = Path(__file__).parent / 'private'
            private.mkdir(exist_ok=True)
            extension = 'md' if platform == 'genesis' else 'sfc'
            target = private / f'{platform}_{region.lower()}.{extension}'
            if target.exists():
                assert target.read_bytes() == image
            else:
                with target.open('xb') as f:
                    f.write(image)


if __name__ == '__main__':
    main()
