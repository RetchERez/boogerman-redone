"""Local-only libretro controller and video driver."""

import ctypes as c
from pathlib import Path

UINT = c.c_uint
PTR = c.c_void_p
SIZE = c.c_size_t
JOY = {"Start": 3, "Up": 4, "Down": 5, "Left": 6, "Right": 7}


class SystemInfo(c.Structure):
    _fields_ = [("name", c.c_char_p), ("version", c.c_char_p),
                ("extensions", c.c_char_p), ("need_fullpath", c.c_bool),
                ("block_extract", c.c_bool)]


class GameInfo(c.Structure):
    _fields_ = [("path", c.c_char_p), ("data", PTR), ("size", SIZE), ("meta", c.c_char_p)]


class Libretro:
    def __init__(self, library, rom, scratch):
        self.library = Path(library).resolve()
        self.rom = Path(rom).resolve()
        self.core = c.CDLL(str(self.library))
        self.scratch = str(Path(scratch).resolve()).encode()
        self.pixel_format = 0
        self.controls = 0
        self.frames = 0
        self.video_callbacks = 0
        self.capture = False
        self.video = None
        self.input_log = []
        core = self.core
        callbacks = [
            ("environment", c.CFUNCTYPE(c.c_bool, UINT, PTR), self.environment),
            ("video_refresh", c.CFUNCTYPE(None, PTR, UINT, UINT, SIZE), self.video_refresh),
            ("audio_sample", c.CFUNCTYPE(None, c.c_int16, c.c_int16), lambda left, right: None),
            ("audio_sample_batch", c.CFUNCTYPE(SIZE, PTR, SIZE), lambda data, count: count),
            ("input_poll", c.CFUNCTYPE(None), lambda: None),
            ("input_state", c.CFUNCTYPE(c.c_int16, UINT, UINT, UINT, UINT), self.input_state),
        ]
        self.callbacks = []
        for name, signature, function in callbacks:
            callback = signature(function)
            self.callbacks.append(callback)
            setter = getattr(core, f"retro_set_{name}")
            setter.argtypes = [signature]
            setter(callback)
        core.retro_get_system_info.argtypes = [c.POINTER(SystemInfo)]
        core.retro_load_game.argtypes = [c.POINTER(GameInfo)]
        core.retro_load_game.restype = c.c_bool
        core.retro_get_memory_data.argtypes = [UINT]
        core.retro_get_memory_data.restype = PTR
        core.retro_get_memory_size.argtypes = [UINT]
        core.retro_get_memory_size.restype = SIZE
        core.retro_init()
        info = SystemInfo()
        core.retro_get_system_info(c.byref(info))
        self.identity = f"{info.name.decode()} {info.version.decode()}"
        # BlastEm's default profile places Genesis A and B on different
        # RetroPad inputs than the Genesis Plus GX profile does.
        action_buttons = {"A": 0, "B": 8, "C": 11} if self.identity.startswith("BlastEm") else {
            "A": 1, "B": 0, "C": 8
        }
        self.buttons = {**JOY, **action_buttons}
        rom_data = self.rom.read_bytes()
        self.buffer = c.create_string_buffer(rom_data)
        game = GameInfo(str(self.rom).encode(), None, 0, None)
        if not info.need_fullpath:
            game.data = c.cast(self.buffer, PTR)
            game.size = len(rom_data)
        if not core.retro_load_game(c.byref(game)):
            core.retro_deinit()
            raise RuntimeError(f"{self.identity} could not load the supplied ROM")
        core.retro_set_controller_port_device(0, 1)

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.core.retro_unload_game()
        self.core.retro_deinit()

    def environment(self, command, data):
        if command == 10:  # SET_PIXEL_FORMAT
            value = c.cast(data, c.POINTER(c.c_int))[0]
            if value not in (0, 1, 2):
                return False
            self.pixel_format = value
            return True
        if command in (9, 30, 31):  # System, content and save directories
            c.cast(data, c.POINTER(c.c_char_p))[0] = self.scratch
            return True
        if command in (3, 17):  # GET_CAN_DUPE, GET_VARIABLE_UPDATE
            c.cast(data, c.POINTER(c.c_bool))[0] = command == 3
            return True
        if command in (8, 11, 16, 35, 37, 67, 68):  # Optional frontend notifications
            return True
        if command == (51 | 0x10000):  # GET_INPUT_BITMASKS
            return True
        return False

    def video_refresh(self, data, width, height, pitch):
        self.video_callbacks += 1
        if data and self.capture:
            self.video = (c.string_at(data, height * pitch), width, height, pitch, self.pixel_format)

    def input_state(self, port, device, index, button):
        if port != 0 or device & 0xFF != 1 or index != 0:
            return 0
        if button == 256:
            return self.controls
        return int(button < 16 and bool(self.controls & (1 << button)))

    def run(self, count, *buttons, capture=True):
        if count <= 0:
            raise ValueError("Frame count must be positive")
        self.controls = sum(1 << self.buttons[button] for button in set(buttons))
        self.input_log.append({"frames": count, "buttons": list(buttons)})
        self.capture = capture
        for _ in range(count):
            self.core.retro_run()
        self.frames += count

    def ram(self):
        size = self.core.retro_get_memory_size(2)  # RETRO_MEMORY_SYSTEM_RAM
        data = self.core.retro_get_memory_data(2)
        if not data or size != 65536:
            raise RuntimeError(f"Expected the 64 KiB 68000 work RAM, got {size} bytes")
        return c.string_at(data, size)

    def image(self):
        from PIL import Image

        if self.video is None:
            raise RuntimeError("No frame captured")
        data, width, height, pitch, pixel_format = self.video
        codec = {0: "BGR;15", 1: "BGRX", 2: "BGR;16"}[pixel_format]
        return Image.frombytes("RGB", (width, height), data, "raw", codec, pitch, 1)

