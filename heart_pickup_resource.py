"""Verify the Genesis cape's native resource and its compression dependencies."""

from dataclasses import dataclass
from pathlib import Path


TABLE = 0x09CBC4
RESOURCE = 0xBD
PICKUP_BYTES = 9 * 32


@dataclass(frozen=True)
class Token:
    start: int
    end: int
    source: int | None


def genesis_resource(image, index):
    offset = TABLE + index * 4
    current = int.from_bytes(image[offset:offset + 4], 'big')
    following = int.from_bytes(image[offset + 4:offset + 8], 'big')
    start = TABLE + (current & 0xFFFFFF)
    end = TABLE + (following & 0xFFFFFF) - bool(current & 0x20000000)
    return start, image[start:end]


def decode_genesis(resource):
    """Decode the cartridge's low-bit-first flags and 4 KiB absolute ring offsets."""
    output = bytearray()
    ring = bytearray(4096)
    tokens = []
    groups = [(0, 2)]
    cursor = 2
    while cursor < len(resource):
        flags = resource[cursor]
        cursor += 1
        for bit in range(8):
            if cursor == len(resource):
                break
            start = len(output)
            if flags & (1 << bit):
                output.append(resource[cursor])
                ring[start & 0xFFF] = resource[cursor]
                cursor += 1
                tokens.append(Token(start, start + 1, None))
            else:
                low, high = resource[cursor:cursor + 2]
                source = ((high & 15) << 8) | low
                count = (high >> 4) + 3
                for index in range(count):
                    value = ring[(source + index) & 0xFFF]
                    ring[len(output) & 0xFFF] = value
                    output.append(value)
                tokens.append(Token(start, start + count, source))
                cursor += 2
        groups.append((len(output), cursor))
    return bytes(output), groups, tokens


def main():
    folder = Path(__file__).resolve().parent / 'private'
    capture = (folder / 'campaign-inputs/gens11b-4D235D9B-4876-retry.vram').read_bytes()
    for name in ('genesis_usa.md', 'genesis_europe.md'):
        start, stream = genesis_resource((folder / name).read_bytes(), RESOURCE)
        art, boundaries, tokens = decode_genesis(stream)
        assert art[:PICKUP_BYTES] == capture[0xF280:0xF280 + PICKUP_BYTES]
        boundaries = [pair for pair in boundaries if PICKUP_BYTES <= pair[0] < PICKUP_BYTES + 48]
        cross_reads = [token for token in tokens if token.start >= PICKUP_BYTES and token.source is not None
                       and token.source < PICKUP_BYTES]
        print(name, f'BD at {start:06X}', len(stream), 'encoded bytes', len(art), 'VRAM bytes',
              'nearby flag boundaries', boundaries, 'later reads of pickup ring bytes', len(cross_reads))


if __name__ == '__main__':
    main()
