"""Read a terminal BlastEm 68000 register sample without retaining a save state."""

import ctypes as c
import struct


def sample(game):
    if game.identity != 'BlastEm 1.0.1-pre':
        raise ValueError('The private sample expects the reviewed BlastEm core format')
    core = game.core
    core.retro_serialize_size.restype = c.c_size_t
    core.retro_serialize.argtypes = (c.c_void_p, c.c_size_t)
    core.retro_serialize.restype = c.c_bool
    allocation = core.retro_serialize_size()
    buffer = c.create_string_buffer(allocation)
    if not core.retro_serialize(buffer, allocation):
        raise RuntimeError('BlastEm register sample failed')
    size = c.sizeof(c.c_size_t)
    used = c.c_size_t.from_buffer(buffer).value
    if not 90 <= used <= allocation - size:
        raise ValueError('Unrecognized BlastEm state length')
    section, payload = struct.unpack_from('>HI', buffer, size)
    if section != 1 or not 85 <= payload <= used:
        raise ValueError(f'Unrecognized BlastEm first section ({section}, {payload})')
    a4, = struct.unpack_from('>I', buffer, size + 6 + 12 * 4)
    pc, sr, cycles = struct.unpack_from('>IHI', buffer, size + 6 + 17 * 4)
    return pc, sr, cycles, a4
