"""Run verified private game images with the publication's recording emulator."""

import argparse
import csv
import ctypes as c
from ctypes import wintypes
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory
import time

from replay_genesis_campaign import movie, root
from verify_inputs import INPUTS, hashes, verify_identity


def delay_inputs(source, target, frame, count):
    """Extend the existing button hold before a known input transition."""
    controls = movie(source)
    if not 2 <= frame <= len(controls) or not 1 <= count <= 12:
        raise ValueError('Expected an existing frame and a delay from 1 to 12 frames')
    data = source.read_bytes()
    position = 64 + (frame - 1) * 3
    target.write_bytes(data[:position] + data[position - 3:position] * count + data[position:])


def splice_inputs(source, target, prefix, resume):
    controls = movie(source)
    if not 2 <= resume <= prefix <= len(controls):
        raise ValueError('Expected a prefix boundary and an earlier resume frame')
    data = source.read_bytes()
    target.write_bytes(data[:64 + (prefix - 1) * 3] + data[64 + (resume - 1) * 3:])


def pal_anchors(reference):
    """Find the gameplay-clock reset for each consecutive room in the USA control."""
    with reference.open(newline='') as stream:
        rows = list(csv.DictReader(stream))
    anchors = []
    prior_level = None
    prior_tick = 0
    for row in rows:
        level, tick = int(row['level']), int(row['game_tick'])
        if level != prior_level:
            awaiting_reset = level >= 6
            prior_level = level
        if awaiting_reset and tick < 3 < prior_tick:
            anchors.append((level, int(row['frame'])))
            awaiting_reset = False
        prior_tick = tick
    return anchors


def tick_controls(reference, anchors, controls):
    """Index the recorded controller bytes by room, gameplay tick and subframe."""
    with reference.open(newline='') as stream:
        rows = list(csv.DictReader(stream))
    rooms = []
    for index, (level, start) in enumerate(anchors):
        end = anchors[index + 1][1] if index + 1 < len(anchors) else len(rows)
        ticks = {}
        for row in rows[start - 1:end - 1]:
            if int(row['level']) != level:
                break
            frame, tick = int(row['frame']), int(row['game_tick'])
            if frame >= len(controls):
                break
            ticks.setdefault(tick, bytearray()).append(controls[frame])
        rooms.append(ticks)
    return 'return {' + ','.join(
        '{' + ','.join(f'[{tick}]={{{",".join(map(str, masks))}}}' for tick, masks in ticks.items()) + '}'
        for ticks in rooms) + '}\n'


def frozen_controls(path, last_frame):
    with path.open(newline='') as stream:
        reader = csv.DictReader(stream)
        if reader.fieldnames != ['frame', 'mask']:
            raise ValueError('Expected a captured PAL frame/mask log')
        rows = [(int(row['frame']), int(row['mask'])) for row in reader]
    if not rows or not 1 <= rows[0][0] < last_frame or rows[-1][0] < last_frame - 1 or any(
        frame != rows[0][0] + index or not 0 <= mask <= 255
        for index, (frame, mask) in enumerate(rows)
    ):
        raise ValueError('PAL input log is invalid, incomplete, or nonconsecutive')
    return rows[0][0], bytes(mask for frame, mask in rows if frame < last_frame)


def hide_test_windows(process_id):
    user = c.windll.user32
    callback_type = c.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    user.GetWindowThreadProcessId.argtypes = (wintypes.HWND, c.POINTER(wintypes.DWORD))
    user.ShowWindow.argtypes = (wintypes.HWND, c.c_int)

    @callback_type
    def window(handle, _):
        owner = wintypes.DWORD()
        user.GetWindowThreadProcessId(handle, c.byref(owner))
        if owner.value == process_id:
            user.ShowWindow(handle, 0)
        return True

    user.EnumWindows(window, 0)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--candidate', type=Path)
    parser.add_argument('--frames', type=int, default=72746)
    parser.add_argument('--trace-writers', action='store_true')
    parser.add_argument('--trace-pickup-art', action='store_true')
    parser.add_argument('--capture-final', action='store_true')
    parser.add_argument('--capture-vram', action='store_true', help='Write a private final-frame VRAM snapshot')
    variation = parser.add_mutually_exclusive_group()
    variation.add_argument('--delay-inputs', metavar=('FRAME', 'COUNT'), type=int, nargs=2)
    variation.add_argument('--splice-inputs', metavar=('PREFIX', 'RESUME'), type=int, nargs=2)
    variation.add_argument('--pal-room-inputs', action='store_true')
    variation.add_argument('--pal-tick-inputs', action='store_true', help='Retarget input by gameplay tick after the first sewer')
    variation.add_argument('--pal-frozen-input', type=Path, help='Replay captured PAL inputs by video frame')
    parser.add_argument('--pal-room-bias', type=int, choices=range(-4, 5), default=0)
    parser.add_argument('--tag', default='', choices=('', '-retry'))
    args = parser.parse_args()
    args.pal_room_inputs |= args.pal_tick_inputs
    private = root / 'private'
    recordings = private / 'campaign-inputs'
    inputs = recordings / 'axand-boogerman-2526M.gmv'
    movie(inputs)
    base = private / 'genesis_usa.md'
    verify_identity(base.read_bytes(), 'genesis')
    image = (args.candidate or base).resolve()
    if args.pal_room_inputs or args.pal_frozen_input:
        pal = (private / 'genesis_europe.md').read_bytes()
        expected = next(identity for platform, region, _, identity in INPUTS
                        if (platform, region) == ('genesis', 'Europe'))
        if any(hashes(pal)[field] != value for field, value in expected.items()):
            parser.error('The exact Europe cartridge is required')
        if image.read_bytes()[0x1F0:0x200] != pal[0x1F0:0x200]:
            parser.error('PAL input options require the Europe revision')
    crc = hashes(image.read_bytes())['crc32']
    executable = private / 'gens11b/install/gens_11b.exe'
    route = ''
    if args.delay_inputs:
        route = '-delay-' + '-'.join(map(str, args.delay_inputs))
    if args.splice_inputs:
        route = '-splice-' + '-'.join(map(str, args.splice_inputs))
    if args.pal_room_inputs:
        route = '-pal-rooms' + (f'-bias{args.pal_room_bias:+d}' if args.pal_room_bias else '')
    if args.pal_tick_inputs:
        route += '-ticks'
    if args.pal_frozen_input:
        first_frame, frozen = frozen_controls(args.pal_frozen_input, args.frames)
        route = f'-pal-frozen-{first_frame}-{sha256(frozen).hexdigest()[:12]}'
    output = recordings / f'gens11b-{crc}-{args.frames}{route}{args.tag}.csv'
    with TemporaryDirectory(prefix='gens11b-test-', dir=private) as directory:
        staging = Path(directory)
        done = staging / 'done.txt'
        if args.capture_vram:
            isolated_rom = staging / (staging.name + '.md')
            shutil.copyfile(image, isolated_rom)
            image = isolated_rom
        if args.delay_inputs:
            adapted = staging / 'adapted.gmv'
            delay_inputs(inputs, adapted, *args.delay_inputs)
            inputs = adapted
        if args.splice_inputs:
            adapted = staging / 'adapted.gmv'
            splice_inputs(inputs, adapted, *args.splice_inputs)
            inputs = adapted
        lua = (root / 'gens11b_campaign.lua').read_text(encoding='utf-8')
        lua = lua.replace('OUTPUT_CSV', json.dumps(output.as_posix())).replace(
            'OUTPUT_DONE', json.dumps(done.as_posix())).replace('LAST_FRAME', str(args.frames))
        lua = lua.replace('TRACE_WRITERS', 'true' if args.trace_writers else 'false').replace(
            'OUTPUT_WRITERS', json.dumps(output.with_suffix('.writes.csv').as_posix()))
        lua = lua.replace('CAPTURE_FINAL', 'true' if args.capture_final else 'false').replace(
            'OUTPUT_GD', json.dumps(output.with_suffix('.gd').as_posix()))
        lua = lua.replace('CAPTURE_VRAM', 'true' if args.capture_vram else 'false').replace(
            'OUTPUT_VRAM', json.dumps(output.with_suffix('.vram').as_posix()))
        lua = lua.replace('TRACE_PICKUP_ART', 'true' if args.trace_pickup_art else 'false').replace(
            'OUTPUT_PICKUP_ART', json.dumps(output.with_suffix('.pickup.csv').as_posix()))
        if args.pal_room_inputs:
            reference = recordings / 'gens11b-1A7A2BEC-77500-retry.csv'
            raw_controls = staging / 'controls.bin'
            controls = movie(inputs)
            raw_controls.write_bytes(controls)
            room_anchors = pal_anchors(reference)
            anchors = 'return {' + ','.join(f'{{{level},{frame}}}' for level, frame in room_anchors) + '}\n'
            anchors_path = staging / 'anchors.lua'
            anchors_path.write_text(anchors, encoding='ascii')
            ticks_path = staging / 'ticks.lua'
            if args.pal_tick_inputs:
                ticks_path.write_text(tick_controls(reference, room_anchors, controls), encoding='ascii')
            prefix = (root / 'gens11b_pal_rooms.lua').read_text(encoding='utf-8')
            prefix = prefix.replace('RAW_CONTROLS', json.dumps(raw_controls.as_posix()))
            prefix = prefix.replace('ROOM_ANCHORS', json.dumps(anchors_path.as_posix()))
            prefix = prefix.replace('ROOM_LOG', json.dumps(output.with_suffix('.anchors.csv').as_posix()))
            prefix = prefix.replace('INPUT_LOG', json.dumps(output.with_suffix('.inputs.csv').as_posix()))
            prefix = prefix.replace('ROOM_BIAS', str(args.pal_room_bias))
            prefix = prefix.replace('TICK_CONTROLS', json.dumps(ticks_path.as_posix()) if args.pal_tick_inputs else 'nil')
            lua = prefix + lua.replace('    gens.frameadvance()', '    room_input()\n    gens.frameadvance()')
            lua = lua.replace('output:close()', 'output:close()\nclose_room_inputs()')
        if args.pal_frozen_input:
            raw_controls = staging / 'frozen.bin'
            raw_controls.write_bytes(frozen)
            prefix = (root / 'gens11b_pal_frozen.lua').read_text(encoding='utf-8')
            prefix = prefix.replace('FROZEN_CONTROLS', json.dumps(raw_controls.as_posix()))
            prefix = prefix.replace('FIRST_FRAME', str(first_frame))
            lua = prefix + lua.replace('    gens.frameadvance()', '    frozen_input()\n    gens.frameadvance()')
        script = staging / 'campaign.lua'
        script.write_text(lua, encoding='utf-8')
        info = subprocess.STARTUPINFO()
        info.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        info.wShowWindow = subprocess.SW_HIDE
        command = ' '.join(f'"{item}"' if not str(item).startswith('-') else str(item) for item in
                           (executable, '-rom', image, '-play', inputs, '-lua', script))
        with subprocess.Popen(command, cwd=staging, startupinfo=info) as process:
            try:
                limit = time.monotonic() + 180
                while not done.is_file() and process.poll() is None and time.monotonic() < limit:
                    hide_test_windows(process.pid)
                    time.sleep(0.1)
                if not done.is_file():
                    raise RuntimeError(f'No complete Gens movie run marker. Telemetry path {output.name}')
            finally:
                if process.poll() is None:
                    process.terminate()
        if args.capture_vram:
            vram = output.with_suffix('.vram')
            if not vram.is_file() or vram.stat().st_size != 65536:
                states = list(staging.glob(f'{staging.name}*.gs9'))
                states.extend(executable.parent.glob(f'{staging.name}*.gs9'))
                if len(states) != 1:
                    raise RuntimeError(f'Missing isolated VRAM snapshot for {staging.name}')
                state = states[0].read_bytes()
                if not state.startswith(b'GST') or len(state) < 0x2247C:
                    raise RuntimeError('Unexpected Gens snapshot format')
                vram.write_bytes(state[0x12478:0x22478])
    with output.open(newline='') as stream:
        previous = None
        transitions = []
        count = 0
        for row in csv.DictReader(stream):
            count += 1
            if row['level'] != previous:
                transitions.append((int(row['frame']), int(row['level'])))
                previous = row['level']
    if count < args.frames - 1:
        raise RuntimeError(f'Gens returned only {count} sampled frames')
    print(crc, 'transitions:', transitions)


if __name__ == '__main__':
    main()
