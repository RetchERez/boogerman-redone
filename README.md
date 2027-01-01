# Boogerman: Redone

By RetchERezzed

## Download for your console

| Console | Current version | Regions | Download |
| --- | --- | --- | --- |
| **Sega Genesis / Mega Drive** | **v1.2** | USA and Europe | [Genesis BPS ZIP](https://github.com/RetchERez/boogerman-redone/releases/download/v1.2/Boogerman_Redone_Genesis_v1.2.zip) · [Release notes](https://github.com/RetchERez/boogerman-redone/releases/tag/v1.2) |
| **Super Nintendo (SNES)** | **v1.0** | USA and Europe | [SNES BPS ZIP](https://github.com/RetchERez/boogerman-redone/releases/download/v1.0/Boogerman_Redone_SNES_v1.0.zip) · [Release notes](https://github.com/RetchERez/boogerman-redone/releases/tag/v1.0) |

Each ZIP has a separate folder for USA and Europe. Genesis v1.2 makes the top-center hearts larger and carries forward the graphics fix from v1.1. SNES v1.0 is the current Super Nintendo release.

## Install

1. Open the folder that matches your ROM's region.
2. Apply **Main** to a clean, headerless ROM with a BPS patcher. Choose **Main with Default Health Cape** instead if you prefer the original health-dependent cape colors.

The separate **Default Health Cape for Main** add-on is for a ROM already patched with Main from the same console, region, and version. To update Genesis from an older version, start with a clean ROM.

Redone adds a heart HUD and replaces cape pickups with hearts while keeping the original gameplay balance.

## Source and QA

- Genesis v1.2 [build instructions](BUILD_GENESIS_V1.2.md) and [QA results](RELEASE_QA_V1.2.md)
- SNES v1.0 [QA results](RELEASE_QA.md)

## Layout

- `Boogerman_v1_Project/tools` contains the guarded BPS tools and original tile encoder. `manifests` are research-stage records.
- `Boogerman_v1_Project/src` contains the independently assembled SNES and Genesis Health Bar Only source. `assemble_snes_h.py` and `assemble_genesis_h.py` assemble or stage guarded private candidate images. `tools/healthbar_tiles.py` and `tools/heart_pickup_tiles.py` generate the original HUD and pickup artwork.
- `Boogerman_v1_Project/tests` exercises the guarded region matrix, synthetic BPS routes, and glyph logic.
- `verify_inputs.py`, `run_baselines.py`, `genesis_password.py`, and the Lua scripts run local verification and probes. They use the ignored `private` subdirectory for inputs and capture data.
- `genesis_trace_shim.c` uses the native CPU hooks in Genesis Plus GX commit `6f6d34f43e4bb691588361f99f0733b78424c698`. The ordinary mode reads and logs emulated state. The opt-in `REDONE_BONUS_FIXTURE` applies the documented native bonus-health state during the scripted first-stage route. The emulator itself is a separate dependency.
- `AUDIT.md` records the private Default Health Cape and four-HP ingress experiments. Compile flags keep those fixtures separate from the public Healthbar Only candidates. No experimental BPS files are bundled here.

## Reproducing measured runs

Python 3.10 or newer runs the guard tests. Pillow is optional for libretro screenshot capture when using an explicit core. The Mesen probes use 2.2.1. Use a local SNES or Genesis libretro core appropriate to the test requested. Capstone with 68000 and 65816 support is required for `static_probe.py`.

1. Extract the original user-supplied CP00B handoff into `Boogerman_v1_Handoff` beside these scripts. Keep the separately supplied design and cartridge archives in the local Downloads folder. Run `python verify_inputs.py --stage` to validate and stage the exact private working copies.
2. From `Boogerman_v1_Project`, run `python -m unittest discover -s tests -v`.
3. Run `python run_baselines.py snes --mesen PATH --toggle y`. Mesen trials default to `AllZeros` for repeatability and use `--doNotSaveSettings`. Add `--snes-canary` to probe the score-row transfer. Use `--unpaused --cape-canary` for the fixed-color debugger experiment. These diagnostic options execute on a clean ROM and can alter emulator rendering state during that session.
4. Run `python run_baselines.py snes --mesen PATH --password-probe deodor-ant` for the attack trial. Add `--ammo-probe` to trace ammunition and contact, and `--ant-reaction` to move away four video frames after the rise starts. Use `--region Europe` for the matching PAL cartridge. The other `--password-probe` choices stop after checking boss entry.
5. Run `python run_baselines.py genesis_plus_gx --region USA --core PATH` or select `Europe`, `blastem`, and the matching core. The equivalent Genesis Deodor Ant route is `python genesis_password.py USA --core-path PATH --symbols 3 2 7 4 --attack-probe`. The symbol arguments represent upward presses from the default password icon, one count per position.
6. To reproduce the observational Genesis emulator build on Linux, insert the shim immediately before `retro_run` in the pinned upstream `libretro/libretro.c`, add `boogerman_trace_next_frame()` at the beginning of that function, and build with `CFLAGS=-fcommon make -f Makefile.libretro HOOK_CPU=1 HAVE_CHD=0`.

## Private candidate assembly

- SNES requires Asar. Run `python Boogerman_v1_Project/tools/assemble_snes_h.py BASE ASAR NEW_PRIVATE_DIRECTORY`. The script verifies the base and edits, builds 2 bpp font tiles from original glyph source, and checks the exact changed ranges.
- Add `--platform snes-europe` for the European base. The centered heart candidate uses `--cape-option --capacity-probe --labeled-meter --warm-status --heart-pickup --queued-heart-trial --stage-art-dma`. Review `AUDIT.md` for candidate hashes and timing results before selecting a build. Compare controller replays with `python Boogerman_v1_Project/tools/compare_traces.py BASELINE.csv CANDIDATE.csv --snes-route`.
- Genesis requires GNU binutils for m68k. Assemble `genesis_healthbar.s` with `-m68000`, then link with `--entry=DrawHealthbar -Ttext=0x2f1000 --oformat=binary`. Run `python Boogerman_v1_Project/tools/assemble_genesis_h.py TARGET BASE ASSEMBLED_CODE NEW_PRIVATE_ROM`. TARGET is `genesis` for USA or `genesis-europe` for Europe.
- From the workspace root, build the Genesis USA heart candidate with `sh work/build_genesis_code.sh usa heart` and Europe with `sh work/build_genesis_code.sh europe heart-split`. The scripts use local m68k tools in `work/private/m68k-tools`. Pass `--labeled-meter --boot-sat --heart-pickup` to the guarded Genesis assembler, adding `--split-boot-art` for Europe. `AUDIT.md` lists the private candidate hashes and campaign results.
- `make_h_development_bps.py` accepts a reviewed private candidate and creates an exact-source development patch. Use the same revision selected for the used candidate. `--review`, `--trace`, and `--qa` record the verification before running the guarded builder. Gameplay and release approval are separate from BPS integrity.

The builder emits a patch only when its selected modules have verified edits. The v1.0 `--hud-release` profile requires the complete H/V set and checks both installations of the optional cape. The original all-family build still requires H/V/R. The source checkpoint contains no emulator binaries, cartridge images, save data, game captures, or patch files.

With the verified HUD manifests and final QA report, `python package_hud_release.py PRIVATE_ROM_DIRECTORY QA.md NEW_OUTPUT_DIRECTORY` builds both console archives from the exact bases. The archive contents are BPS patches, installation instructions, hashes, and QA results.
