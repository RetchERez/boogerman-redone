# Boogerman: Redone development source

By RetchERezzed

## Release layout

Boogerman: Redone uses one repository for Genesis USA, Genesis Europe, SNES USA and SNES Europe. The planned v1.0 release has two BPS archives, one per console. Each archive has named USA and Europe folders. Each folder contains Redone Main, Health Bar Only, and the matching Default Health Cape options.

The development builds are in QA. The release needs complete campaigns, route and rebalance checks, and verification of the exact shipping hashes. The repository remains private during this work. The final release will include original patch source, installation instructions, target hashes and QA results.

Apply one clean-base BPS to the matching headerless cartridge dump. Apply an add-on only to the named source build. A clean-base patch and an add-on have different expected source hashes.

This source checkpoint contains the exact-base builder, original health-bar code, and emulator probes used for the playable Healthbar Only development builds. See the QA reports for measured results and outstanding gates.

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
- For the paired-sprite experiment, run `sh work/build_genesis_code.sh usa` or `sh work/build_genesis_code.sh europe` from the workspace root with the local m68k tools in `work/private/m68k-tools`. Pass `--labeled-meter --boot-sat` to the guarded Genesis assembler and supply the assembled regional code. `AUDIT.md` lists the private candidate hashes and campaign results.
- `make_h_development_bps.py` accepts a reviewed private candidate and creates an exact-source development patch. Use the same revision selected for the used candidate. `--review`, `--trace`, and `--qa` record the verification before running the guarded builder. Gameplay and release approval are separate from BPS integrity.

The builder emits a patch only when its selected modules have verified edits. Release mode requires the complete H/V/R set. The source checkpoint contains no emulator binaries, cartridge images, save data, game captures, or patch files.
