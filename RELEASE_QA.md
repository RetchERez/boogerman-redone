# Boogerman: Redone v1.0 QA

By RetchERezzed

Main adds a top-center heart HUD and replaces the health pickup art with hearts. It keeps the cape red between the original hit flashes. Default Health Cape restores the original health-dependent cape colors. Both editions use the original two normal health points and one earned bonus point.

## Tested cartridges

All source and target images are 3,145,728 bytes, with the original Genesis cartridge mapping or FastROM HiROM mapping for SNES. The patch README lists SHA-256 for each clean and patched image.

| Cartridge | Clean CRC32 | Main CRC32 | Main with Default Health Cape CRC32 |
| --- | --- | --- | --- |
| Genesis USA | `1A7A2BEC` | `C31B3690` | `DA6A8B8F` |
| Genesis Europe | `DBC4340C` | `36EC9047` | `AAB5419F` |
| SNES USA | `1899AAFF` | `97724F24` | `1AB89E7F` |
| SNES Europe | `4328BD1B` | `E7D7584D` | `6A1D8916` |

## HUD checks

| ID | Area | Result |
| --- | --- | --- |
| HUD-GENESIS-USA | Genesis USA | Genesis Plus GX observed one or two red hearts in the linked sprite table, plus the bonus tile in an assisted three-point state. Setting Status off removed the meter. Restoring Status brought it back. The Main cape stayed red at settled bonus health, the optional cape cycled its native colors, and both editions flashed on the same damage inputs. The existing Gens 11b recording reached the ending on both exact builds, including a native health pickup and sewer transitions. |
| HUD-GENESIS-EU | Genesis Europe | The same display, Status, damage and palette checks passed in Genesis Plus GX. Gens 11b recorded identical level, health, lives, recovery, ammo, plungers and update state across 18,500 fixed-input frames on clean, Main and the optional edition. That route included a sewer entry and return, a normal stage transition, damage and life restarts. |
| HUD-SNES-USA | SNES USA | In Mesen, the HUD showed two red hearts, displayed the gold bonus after assisted bonus entry, removed it after real damage, and obeyed Status off and on. Main and the optional edition preserved the damage flash and showed their intended settled cape palettes. In Snes9x, both editions matched the clean game through Swamps 3 and a sewer entry. |
| HUD-SNES-EU | SNES Europe | The same display, Status, damage and palette checks passed in Mesen. Snes9x recorded matching position, health, lives, plungers and stage data on clean, Main and the optional edition through Swamps 3, plus a separate death and restart on the attempted sewer approach. |

- All 25 native password destinations per region passed for both editions, for 200 entries. Genesis trials confirmed the destination and 2 HP. A separate Genesis Plus GX video-memory check verified all 608 bytes of stored heart HUD and pickup patterns at all 100 Genesis entries. SNES trials confirmed the two-heart HUD in Mesen.
- In isolated Genesis CPU fixtures, the original pickup routine produced the same HP, bonus flag and palette timer values on clean, Main and the optional edition starting at 1, 2 and 3 HP. In SNES Mesen fixtures with assisted positioning and starting HP, the native actor healed from 1 to 2 and added the bonus from 2 to 3 on both regions and both editions. The pickup's original Redone large and small graphics were read from video memory during the SNES trial.
- Assisted SNES endings reached the original victory branch after seeding boss and player health. On both editions the heart row cleared during settled credits, then two red hearts returned on a warm start. In the clean controls on both regions, the credits Status sentinel `FFFF` persisted and the original score HUD stayed blank during the corresponding restart samples. The boss-only fixture, which left the player at native health, lost the fight. The assisted result covers the HUD transition.
- Genesis sprite-table updates settled within two sampled frames of the measured HP changes. In the deliberately seeded SNES bonus case, the gold heart appeared after 6 frames on USA and 29 on Europe, where the seed fell during a native transition. After ordinary damage, both SNES regions cleared the gold heart within 7 frames.

## Regressions and retests

- The older Genesis Europe loader changed timing enough to spend an extra unit of gas during identical input. A smaller boot loader writes the original Redone art during the native display-memory clear. Both exact final editions matched the clean replay byte for byte on the same 18,500-frame trace.
- The older SNES Europe art uploader changed timing after a life restart. Loading the art through stage graphics DMA resolved the measured divergence. Both final editions matched clean on the cold Swamps replays. The final Swamps 3 entry occurred after 5,792 gameplay samples on USA and 6,065 on Europe.
- The SNES USA sewer attempt collected zero plungers and did not prove a living return. The SNES Europe input-only attempt missed the entry. A separate assisted entry search also did not confirm it. A living round trip with collection and a repeated-route duplication check remain unverified on SNES. Interactive credits controls were exercised during the assisted route without a separate input-effect comparison.
- QA used the exact cartridge builds in Gens 11b, Genesis Plus GX, Snes9x and Mesen. Controller replays and isolated fixtures supplied the coverage. Full campaigns on Genesis Europe and either SNES revision are outside this release's targeted HUD test scope. Hardware and compatibility with the Genesis Password SRAM add-on or SNES French translation remain unverified.

## Patch integrity

GNU m68k and Asar rebuilt all four Main images byte for byte. The guarded builder independently reproduced both editions, and all 18 tooling tests passed. The 12 release BPS routes were checked with Floating IPS v198 and the project patcher. Each agreed byte for byte with the tested target and rejected the wrong region, corrupted input and copier-prefixed input. Applying the optional add-on to Main produced the same image as applying the standalone cape edition to the clean cartridge.
