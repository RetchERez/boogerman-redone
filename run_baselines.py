"""Run local baseline, candidate, and opt-in diagnostic probes."""

import argparse
from collections import Counter
import csv
import ctypes as c
import hashlib
import os
from pathlib import Path
import struct
import subprocess

from retro_driver import Libretro
from verify_inputs import INPUTS, hashes, verify_identity


root = Path(__file__).resolve().parent
projects = root.joinpath('..', '..', '..').resolve()
genesis_tools = projects / '2026-12-23/kid-chameleon-masquerade-v1-0-act/work'
mesen = projects / '2026-12-29/i-want/work/tools/mesen/Mesen.exe'
SNES_PASSWORDS = {
    'deodor-ant': (3, 2, 7),
    'hickboy': (3, 9, 3),
    'revolta': (7, 4, 9),
    'flyboy': (0, 5, 4),
    'boogermeister': (5, 1, 0),
}


def snes(options, toggle, password_probe, canary, cape_canary, mesen_path, ammo,
         candidate=None, bonus=False, password_steps=None, output=None, ram_init='AllZeros',
         capacity_fixture=False, credits_probe=False, debug_ending_probe=False, native_cape_test=0,
         top_hud_test=False, plus_two_pickup=False, region='USA', meter_audit=0, ant_reaction=False):
    entry_bonus_test = int(os.environ.get('REDONE_SNES_ENTRY_BONUS', '0'))
    if entry_bonus_test not in (0, 3, 5):
        raise ValueError('Expected SNES entry bonus fixture output 3 or 5')
    rom = root / 'private' / f'snes_{region.lower()}.sfc'
    verify_identity(rom.read_bytes(), 'snes' if region == 'USA' else 'snes-europe')
    if candidate is not None:
        rom = candidate.resolve()
        print('Candidate identity', hashes(rom.read_bytes()))
    suffix = (f'-password-{password_probe}' if password_probe else
              f'-toggle-{toggle}' if options else '-unpaused')
    if canary:
        suffix += '-canary'
    if cape_canary:
        suffix += '-cape-canary'
    if ammo:
        suffix += '-ammo'
    if candidate is not None:
        suffix += '-candidate'
    if bonus:
        suffix += '-bonus-fixture'
    out = output.resolve() if output else root / 'private' / ('snes-mesen' + suffix)
    out.mkdir(parents=True, exist_ok=True)
    script = out / 'capture.lua'
    template = 'snes_password.lua' if password_probe else 'snes_baseline.lua'
    lua = (root / template).read_text().replace(
        'SCREEN_PREFIX', out.as_posix() + '/frame-').replace(
        'PROBE_OPTIONS', 'true' if options else 'false').replace(
        'TOGGLE_BUTTON', toggle).replace('__TRACE_CANARY__', 'true' if canary else 'false').replace(
        '__CAPE_CANARY__', 'true' if cape_canary else 'false').replace(
        '__BONUS_FIXTURE__', 'true' if bonus else 'false').replace(
        '__CAPACITY_FIXTURE__', 'true' if capacity_fixture else 'false').replace(
        '__NATIVE_CAPE_TEST__', str(native_cape_test)).replace(
        '__TOP_HUD_TEST__', 'true' if top_hud_test else 'false').replace(
        '__PLUS_TWO_PICKUP__', 'true' if plus_two_pickup else 'false').replace(
        '__ENTRY_BONUS_TEST__', str(entry_bonus_test)).replace('__METER_AUDIT__', str(meter_audit))
    if password_probe:
        steps = password_steps if password_steps is not None else SNES_PASSWORDS[password_probe]
        lua = lua.replace('PASSWORD_STEPS', ', '.join(map(str, steps)))
        lua = lua.replace('ANT_ATTACK_PROBE', 'true' if password_probe == 'deodor-ant' else 'false')
        lua = lua.replace('ANT_AMMO_PROBE', 'true' if ammo else 'false')
        lua = lua.replace('ANT_REACTION_PROBE', 'true' if ant_reaction else 'false')
        lua = lua.replace('CREDITS_PROBE', 'true' if credits_probe else 'false', 1)
        lua = lua.replace('CREDITS_PLAYER_FIXTURE', 'true' if os.environ.get('REDONE_CREDITS_PLAYER_FIXTURE') == '1' else 'false', 1)
        lua = lua.replace('CREDITS_GAME_RATE', '50' if region == 'Europe' else '60', 1)
        lua = lua.replace('HEART_PICKUP_TRIAL', 'true' if os.environ.get('REDONE_HEART_PICKUP_TRIAL') == '1' else 'false', 1)
        lua = lua.replace('HEART_PICKUP_ASSIST', 'true' if os.environ.get('REDONE_HEART_PICKUP_ASSIST') == '1' else 'false', 1)
        lua = lua.replace('HEART_PICKUP_SHOWCASE', 'true' if os.environ.get('REDONE_HEART_PICKUP_SHOWCASE') == '1' else 'false', 1)
        pickup_hp = int(os.environ.get('REDONE_HEART_PICKUP_START_HP', '0'))
        if not 0 <= pickup_hp <= 5:
            raise ValueError('The pickup fixture requires 1 through 5 HP or zero for unassisted health')
        lua = lua.replace('HEART_PICKUP_START_HP', str(pickup_hp), 1)
        lua = lua.replace('DEBUG_ENDING_PROBE', 'true' if debug_ending_probe else 'false', 1)
    if os.environ.get('REDONE_NATIVE_CAPE_OAM') == '1':
        if password_probe:
            raise ValueError('The native-cape display trial uses the ordinary first stage')
        lua += '\n' + (root / 'snes_native_cape_probe.lua').read_text(encoding='utf-8')
    if os.environ.get('REDONE_FILLED_CAPE_ART') == '1':
        if password_probe:
            raise ValueError('The filled-cape art trial uses the ordinary first stage')
        lua += '\n' + (root / 'snes_filled_cape_preview.lua').read_text(encoding='utf-8')
    script.write_text(lua, encoding='utf-8')
    timeout = 240 if credits_probe else 90 if ammo else 45
    run = subprocess.run([str(mesen_path.resolve()), '--testrunner', f'--timeout={timeout}', '--allowIoOsAccess',
                          '--doNotSaveSettings', f'--snes.ramPowerOnState={ram_init}',
                          str(rom), str(script)], cwd=out, capture_output=True, timeout=timeout + 10)
    (out / 'stdout.log').write_bytes(run.stdout)
    (out / 'stderr.log').write_bytes(run.stderr)
    lines = run.stdout.decode(errors='replace').splitlines()
    print(f'Mesen SHA256 {hashlib.sha256(mesen_path.read_bytes()).hexdigest()} exit {run.returncode}; '
          f'power-on RAM {ram_init}')
    print('\n'.join(lines[-22:]))
    run.check_returncode()
    marker = 'FRAME,2760,'
    if native_cape_test:
        marker = 'NATIVE_CAPE_TEST_DONE'
    elif entry_bonus_test:
        marker = f'ENTRY_BONUS_HP,{entry_bonus_test}'
    elif password_probe:
        marker = 'PASSWORD_CAPTURE_DONE'
    if not any(marker in line for line in lines):
        raise RuntimeError('Lua probe failed to reach its stopping frame')
    return out


def snes_secondary(library, candidate=None, output=None, region='USA'):
    # The shared frontend adapter drives libretro input/video independently of CPU type.
    rom = root / 'private' / f'snes_{region.lower()}.sfc'
    verify_identity(rom.read_bytes(), 'snes' if region == 'USA' else 'snes-europe')
    if candidate is not None:
        rom = candidate.resolve()
    out = output.resolve() if output else root / 'private' / ('snes9x-candidate' if candidate else 'snes9x')
    out.mkdir(parents=True, exist_ok=True)
    with Libretro(library, rom, out) as game, (out / 'frames.csv').open('w', newline='') as f:
        game.buttons['B'] = 0
        size = game.core.retro_get_memory_size(2)
        assert size == 0x20000, size
        ram = game.core.retro_get_memory_data(2)
        assert ram
        writer = csv.writer(f)
        writer.writerow(('frame', 'input', 'hp_7e0ef8', 'timer_7e0238', 'tries_7e0216',
                         'score24', 'plungers', 'mucus', 'gas', 'milk', 'chili', 'objects_sha256'))
        previous = None
        for frame in range(2200):
            buttons = []
            if 690 <= frame < 1000:
                if frame < 720:
                    buttons.append('Left')
                if frame % 60 < 3:
                    buttons.append('Start')
                if 25 <= frame % 60 < 28:
                    buttons.append('B')
                if 45 <= frame % 60 < 48:
                    buttons.append('Down')
            elif 1000 <= frame < 1340:
                if frame % 68 < 3:
                    buttons.append('Start')
                if 30 <= frame % 68 < 33:
                    buttons.append('B')
            elif 1380 <= frame < 1990:
                if frame % 180 < 125:
                    buttons.append('Right')
                elif frame % 180 >= 155:
                    buttons.append('Left')
                if frame % 88 < 10:
                    buttons.append('B')
            elif frame == 2010:
                buttons.append('Start')
            elif frame == 2050:
                buttons.append('B')
            game.run(1, *buttons, capture=frame == 1949)
            fields = tuple(int.from_bytes(c.string_at(ram + pos, 2), 'little')
                           for pos in (0x0EF8, 0x0238, 0x0216))
            resources = (int.from_bytes(c.string_at(ram + 0x021E, 3), 'little'),
                         *(int.from_bytes(c.string_at(ram + pos, 2), 'little')
                           for pos in (0x021A, 0x0224, 0x0226, 0x0228, 0x022A)))
            objects = hashlib.sha256(c.string_at(ram + 0x0B60, 0x11D0 - 0x0B60)).hexdigest()
            writer.writerow((frame + 1, '+'.join(buttons), *fields, *resources, objects))
            if fields[0] != previous:
                print(frame + 1, fields)
                previous = fields[0]
        print(f'{game.identity}: {game.frames} frames; captured dimensions {game.video[1:3]}')
        print(f'Core SHA256 {hashlib.sha256(library.read_bytes()).hexdigest()}')


def genesis(core_name, region, override, options_probe, unpaused, candidate=None, output=None,
            blastem_cpu_frame=None):
    try:
        import PIL
    except ModuleNotFoundError:
        if not override:
            raise
        PIL = None

    rom = root / 'private' / f'genesis_{region.lower()}.md'
    identity = hashes(rom.read_bytes())
    expected = next(expected for platform, name, _, expected in INPUTS
                    if platform == 'genesis' and name == region)
    assert all(identity[key] == value for key, value in expected.items())
    if candidate is not None:
        rom = candidate.resolve()
        print('Candidate identity', hashes(rom.read_bytes()))
    library = override or genesis_tools / 'tools' / f'{core_name}_libretro.dll'
    out = root / 'private' / ('-'.join((core_name, region.lower(), 'trace')) if override else
                              core_name if region == 'USA' else f'{core_name}-europe')
    if options_probe:
        out = out.with_name(out.name + '-options')
    if unpaused:
        out = out.with_name(out.name + '-unpaused')
    if candidate is not None:
        out = out.with_name(out.name + '-candidate')
    if os.environ.get('REDONE_BONUS_FIXTURE'):
        out = out.with_name(out.name + '-bonus-fixture')
    out = output or out
    out.mkdir(parents=True, exist_ok=True)
    with Libretro(library, rom, out) as game, (out / 'frames.csv').open('w', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(('frame', 'input', 'bytes_1a3e', 'bytes_0248', 'bytes_0266', 'bytes_0288', 'bytes_0254',
                         'objects_sha256', 'resource_bytes'))
        changes = []
        previous = None
        hp_counts = Counter()
        for frame in range(3020 if options_probe else 2200):
            buttons = []
            if 740 <= frame < 1020:
                if frame < 778:
                    buttons.append('Left')
                if frame % 60 < 3:
                    buttons.append('Start')
                if 25 <= frame % 60 < 28:
                    buttons.append('C')
                if 45 <= frame % 60 < 48:
                    buttons.append('Down')
            elif 1020 <= frame < 1340:
                if frame % 68 < 3:
                    buttons.append('Start')
                if 30 <= frame % 68 < 33:
                    buttons.append('C')
            elif frame >= 1380 and (frame < 2090 or unpaused):
                if frame % 180 < 125:
                    buttons.append('Right')
                elif frame % 180 >= 155:
                    buttons.append('Left')
                if frame % 88 < 10:
                    buttons.append('C')
            elif 2095 <= frame < 2104:
                buttons.append('Start')
            elif 2120 <= frame < 2129:
                buttons.append('B')
            elif options_probe:
                if any(start <= frame < start + 8 for start in (2200, 2220, 2240, 2270, 2290, 2310)):
                    buttons.append('Right')
                elif 2340 <= frame < 2348:
                    buttons.append('A')
                elif 2430 <= frame < 2438:
                    buttons.append('Start')
                elif 2530 <= frame < 2538:
                    buttons.append('Start')
                elif 2590 <= frame < 2598:
                    buttons.append('B')
                elif 2700 <= frame < 2708:
                    buttons.append('A')
                elif 2800 <= frame < 2808:
                    buttons.append('Start')
            capture = (PIL or os.environ.get('REDONE_FILLED_CAPE_ART')) and frame in (
                649, 819, 1079, 1319, 1499, 1949, 2112, 2198, 2265, 2334, 2390, 2490, 2860)
            game.run(1, *buttons, capture=capture)
            if capture:
                if PIL:
                    game.image().save(out / f'frame-{frame + 1}.png')
                elif game.video is not None:
                    pixels, width, height, pitch, pixel_format = game.video
                    (out / f'frame-{frame + 1}.raw').write_bytes(
                        struct.pack('<4I', width, height, pitch, pixel_format) + pixels)
            try:
                ram = game.ram()
            except RuntimeError:
                continue
            if options_probe and frame in (2265, 2334, 2390, 2490, 2860):
                (out / f'workram-{frame + 1}.raw').write_bytes(ram)
            if unpaused and frame in (1885, 1886, 1887):
                (out / f'actor-window-{frame + 1}.raw').write_bytes(ram[0x1A0E:0x225A])
            values = [ram[offset:offset + 2].hex() for offset in (0x1A3E, 0x0248, 0x0266, 0x0288, 0x0254)]
            actor_hash = hashlib.sha256(ram[0x1A0E:0x225A]).hexdigest()
            writer.writerow((frame + 1, '+'.join(buttons), *values, actor_hash, ram[0x022E:0x0242].hex()))
            hp_counts[values[0]] += 1
            if values[0] != previous:
                changes.append((frame + 1, values))
                previous = values[0]
            if frame + 1 == blastem_cpu_frame:
                from blastem_cpu_sample import sample
                pc, sr, cycles, a4 = sample(game)
                print(f'BLASTEM_CPU_SAMPLE,{frame + 1},PC={pc:06X},SR={sr:04X},cycles={cycles},'
                      f'A4={a4:08X},actor_before={ram[0x1A6C:0x1A6E].hex()},'
                      f'actor_after={game.ram()[0x1A6C:0x1A6E].hex()}')
                break
        dimensions = game.image().size if PIL else 'video capture disabled'
        print(f'{game.identity}: {game.frames} frames; {dimensions}; '
              f'{sum(hp_counts.values())} RAM samples; candidate changes {changes[:25]}')
        print(f'Core SHA256 {hashlib.sha256(library.read_bytes()).hexdigest()}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('target', choices=('snes', 'blastem', 'genesis_plus_gx'))
    parser.add_argument('--region', choices=('USA', 'Europe'), default='USA')
    parser.add_argument('--core', type=Path)
    parser.add_argument('--mesen', type=Path, default=mesen)
    parser.add_argument('--snes-candidate', type=Path)
    parser.add_argument('--genesis-candidate', type=Path)
    parser.add_argument('--bonus-fixture', action='store_true')
    parser.add_argument('--capacity-fixture', action='store_true', help='Sample assisted five-HP presentation')
    parser.add_argument('--unpaused', action='store_true', help='Use the unpaused route')
    parser.add_argument('--toggle', choices=('a', 'down', 'up', 'y', 'x', 'select'), default='a')
    parser.add_argument('--password-probe', nargs='?', const='deodor-ant', choices=SNES_PASSWORDS)
    parser.add_argument('--options-probe', action='store_true')
    parser.add_argument('--snes-canary', action='store_true')
    parser.add_argument('--cape-canary', action='store_true')
    parser.add_argument('--ammo-probe', action='store_true')
    parser.add_argument('--ant-reaction', action='store_true',
                        help='Move away four frames after Deodor Ant starts emerging')
    parser.add_argument('--output', type=Path, help='Isolate private capture output for this run')
    parser.add_argument('--snes-ram-init', choices=('AllZeros', 'AllOnes', 'Random'), default='AllZeros')
    parser.add_argument('--credits-probe', action='store_true', help='Attempt the assisted SNES ending route')
    parser.add_argument('--debug-ending-probe', action='store_true', help='Locate the SNES native ending selector')
    parser.add_argument('--native-cape-test', type=int, choices=(2, 4), default=0,
                        help='Run the isolated SNES pickup CPU fixture at the given capacity')
    parser.add_argument('--top-hud-test', action='store_true', help='Probe the top-center BG3 cells in Mesen')
    parser.add_argument('--meter-audit', type=int, choices=(2, 4), default=0,
                        help='Measure visible heart update timing in the ordinary Mesen route')
    parser.add_argument('--plus-two-pickup', action='store_true', help='Expect capped +2 from the native fixture')
    parser.add_argument('--blastem-cpu-frame', type=int, choices=range(1886, 1889),
                        metavar='{1886,1887,1888}')
    args = parser.parse_args()
    if args.blastem_cpu_frame and args.target != 'blastem':
        parser.error('--blastem-cpu-frame requires BlastEm')
    if args.ant_reaction and (args.target != 'snes' or not args.ammo_probe or args.core):
        parser.error('--ant-reaction requires the Mesen Deodor Ant ammo route')
    if args.target == 'snes':
        if args.ammo_probe and args.password_probe != 'deodor-ant':
            parser.error('Use --password-probe deodor-ant with the ammo route')
        if (args.credits_probe or args.debug_ending_probe) and (args.password_probe != 'boogermeister' or args.core):
            parser.error('The credits probe requires the Mesen Boogermeister password route')
        if args.core:
            snes_secondary(args.core, args.snes_candidate, args.output, args.region)
        else:
            snes(not args.unpaused, args.toggle, args.password_probe, args.snes_canary,
                 args.cape_canary, args.mesen, args.ammo_probe, args.snes_candidate,
                 args.bonus_fixture or args.capacity_fixture, output=args.output,
                 ram_init=args.snes_ram_init, capacity_fixture=args.capacity_fixture,
                 credits_probe=args.credits_probe, debug_ending_probe=args.debug_ending_probe,
                 native_cape_test=args.native_cape_test, top_hud_test=args.top_hud_test,
                 plus_two_pickup=args.plus_two_pickup, region=args.region, meter_audit=args.meter_audit,
                 ant_reaction=args.ant_reaction)
    else:
        genesis(args.target, args.region, args.core, args.options_probe, args.unpaused, args.genesis_candidate,
                args.output, args.blastem_cpu_frame)


if __name__ == '__main__':
    main()
