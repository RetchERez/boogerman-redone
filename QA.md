# Boogerman: Redone development QA

By RetchERezzed

This report records the clean-game baseline for CP01 and CP02. See [Healthbar Only development QA](Boogerman_Redone_Healthbar_Only_QA.md) for the subsequent playable build results and current release gates.

## Clean inputs and tool runs

| Revision | Clean CRC32 | Exact-base result | Independent clean baseline |
| --- | --- | --- | --- |
| Genesis USA | `1A7A2BEC` | SHA-1, size, flat mapping, region, and internal checksum matched | Genesis Plus GX and BlastEm |
| Genesis Europe | `DBC4340C` | SHA-1, size, flat mapping, region, and internal checksum matched | Genesis Plus GX and BlastEm |
| SNES USA | `1899AAFF` | SHA-1, size, FastROM HiROM, region, and internal checksum matched after removing the 512-byte copier prefix from a private copy | Mesen and Snes9x |

All three inputs booted to Flatulent Swamps Level 1 from scripted controller inputs. Each emulator pair observed 2 → 1 HP during gameplay. The tested versions were Genesis Plus GX v1.7.4 `51348f6`, BlastEm 1.0.1-pre, Mesen 2.2.1, and Snes9x 1.63. Genesis instruction traces used an observational build of Genesis Plus GX v1.7.4 at `6f6d34f43e4bb691588361f99f0733b78424c698`. The v1.0 plan records the full input hashes.

The exact-base builder accepted the three intended revisions, rejected Genesis USA and Europe when swapped, and rejected pending manifests in both development and release modes. The current tool suite passed 14 tests, including the three-base synthetic BPS routes and tile encoding checks. Synthetic routes do not count as Redone gameplay validation.

## Health, recovery, and display

| Trace | Observed evidence |
| --- | --- |
| Genesis USA health | `007FD8` initializes the player word at `FF1A3E` to 2. In the first-level trace, `003780` subtracts 1. A different accepted hit path at `0036E4` was observed in Deodor Ant. |
| Genesis Europe health | `00800E` initializes `FF1A3E` to 2. `003780` and `0036E4` were observed in the corresponding first-level and boss traces. Other call sites remain regional. |
| SNES USA health | `C1:004F` initializes the player word at `7E:0EF8`. `C0:1147` writes first-level damage, and `C0:1116` writes the observed boss-arena damage. Mesen write callbacks report the following PC for these stores. |
| Invulnerability | The first-level timer started at 64 ticks and returned to zero 128 unpaused emulator frames later on the three revisions. The SNES options test also observed the timer hold while paused. The shortest possible repeat hit and time to regain control are still unmeasured. |
| SNES status off and on | Y on the selected Status option wrote `0`, then `1`, to the `7E:0230` word. The clean HUD hid and returned. Static disassembly shows the `C0:517C` read and the branch at `C0:517F` before the native status updates. A, Down, Up, X, and Select did not perform the toggle in the attempted runs. |
| SNES score-row probe | A single debugger-written cell at shadow word `7E:4A2C` reached BG3 VRAM byte offset `F62C`. NMI transfers `0x80` bytes from `7E:4A00` to VRAM word `7B00`. The earlier top-row probe at `7E:445A` stayed in RAM during the observed frames. Neither probe modified a ROM. |
| SNES cape-color probe | Disassembly and the debugger observed the native critical-color values at `C0:00C5` and `C0:00CC`. A diagnostic override supplied the native red colors after recovery expired and kept the original control flow. A private snapshot showed a red cape at 1 HP after recovery. The full hit-flash and supercharge paths, common deterministic replay, and a safe cartridge implementation still need verification. |
| Genesis graphics | Working first-stage VDP traces identify the native sprite attribute table at `F000`. The options panel used the VDP window. No region has completed Status off/on tracing or a sprite and VRAM ownership audit. |

The original art source includes full and empty cape glyphs, a visually distinct bonus slot, and a compact SNES score-strip version. Emulator diagnostics still need to prove permanent character tile allocation, palette ownership, and display budget under worst-case game scenes.

## Boss starts

All five password routes reached the intended boss on Genesis USA, Genesis Europe, and SNES USA. The HP figures below are initial values from actor writes after arena entry. They do not measure any additional phase health or total fight damage.

| Boss | Genesis USA | Genesis Europe | SNES USA |
| --- | --- | --- | --- |
| Hickboy | 16 at `01CE08` | 16 at `01CE3E` | 16, callback PC `C2:14F1` |
| Revolta | 16 at `09A78C` | 16 at `09A78C` | 16, callback PC `C2:2FD0` |
| Flyboy | 16 at `0999EA` | 16 at `0999EA` | 16, callback PC `C2:251E` |
| Deodor Ant | 16 at `019310` | 16 at `019346` | 16, callback PC `C1:E3E6` |
| Boogermeister | 10 at `01B7C8` | 10 at `01B7FE` | 16, callback PC `C2:001F` |

The Deodor Ant basic flick run confirmed an accepted 16 → 15 boss write and a one-unit mucus cost on all three revisions. Several other shots consumed ammo without a corresponding boss HP write. Player hits of 2 → 1 and later 1 → 0 were observed in these runs. The 1 → 0 result does not by itself identify the attack type or its collision boundary. No boss HP, damage, collision, or invulnerability changes have been approved from this sample.

A separate input-only depletion attempt did not get both meters empty on any revision. Both Genesis runs showed 32 mucus and 31 gas at the first sampled 1-HP point, then later recovered to fresh health and ammo. The SNES run ended at 0 HP with 23 mucus and 22 gas. These attempts did not reproduce an immediate dual-meter wipe. They also did not establish whether the fight can be finished from an empty inventory.

## Failures and open gates

- BizHawk 2.8 frame sampling worked, but its Genesis bus callback registration returned an empty ID. The native Genesis Plus GX trace hook provided the execution and write evidence on rerun.
- The first scripted title inputs stopped at the title or selected the story. Revised timing reached the first normal stage and all five password destinations. The first early SNES password attempt also stayed on the title and passed after input timing was adjusted.
- A build of the observational Genesis core first failed because its wrapper remapped `fprintf`. Isolating that macro around the trace code fixed the build. The Snes9x package extractor could not create its directory layout on the mounted drive. Extracting just the emulator core by archive member resolved this without installing system software.
- The SNES palette debugger runs have frame alignment differences. Their screenshots are presentation probes, with no deterministic H/HV parity claim.
- Still pending are exhaustive health and reset writers, valid cartridge and graphics ownership on all targets, guarded H then V then R builds, both healing policies, matched attack and collision trials, all campaign and secret routes, SNES warm-new-game HUD and sewer tests, SRAM compatibility, hardware, and release round-trips on real patch targets.

The raw ROMs, emulator screenshots, memory snapshots, and save data are private. This report covers clean-game research and debugger diagnostics.
