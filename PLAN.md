# Boogerman: Redone v1.0

By RetchERezzed

See the [design and evidence audit](Boogerman_Redone_v1.0_Audit.md) for the playable build review, follow-up traces, and outstanding release gates.

## Patch lineup

Pick **Redone** for the full experience or **Health Bar Only** for original gameplay. Add **Default Health Cape** if you want the original health-based cape colors. Redone and Health Bar Only normally use a fixed red cape with the original temporary hit flash. The target cartridges are Genesis USA, Genesis Europe, SNES USA and SNES Europe.

The top-center display uses red hearts for remaining normal HP and a gold heart with a sparkle for the earned bonus hit. Spent slots are transparent. Original heart artwork replaces the cape health pickup and matches its visible dimensions within the native sprite slot. The pickup still uses the original collision and health award.

| Clean-base BPS | Health bar | Health-reactive cape colors | Gameplay |
| --- | --- | --- | --- |
| Redone Main | Yes | Off | Rebalanced |
| Healthbar Only | Yes | Off | Original |
| Health Bar Only + Default Health Cape | Yes | On | Original |
| Gameplay Rebalanced | No | Original palette behavior mapped to the new health scale | Rebalanced |
| Redone Main + Default Health Cape | Yes | On | Rebalanced |

Keep Redone and Health Bar Only easy to find for each revision. Put the variants and exact-source upgrades in `Extras`. The two Default Health Cape add-ons target Redone or Health Bar Only respectively. Apply just one clean-base BPS per clean ROM.

## Balancing decisions for v1.0

Keep vanilla hit invulnerability in the first five-HP candidate. The initial runs observed 2 → 1 damage followed by an invulnerability counter on all three targets. They did not measure the earliest accepted re-hit under sustained contact. A longer global timer could obscure a collision problem and alter ordinary hazards across the campaign.

1. **Health and cape pickups.** Start the capacity-only candidate at four normal HP plus one cape bonus. Preserve confirmed recovery and transition behavior by context. Compare full cape recovery to four with +2 capped at four using matched routes. Record encounters, cape availability, critical HP, deaths, and time. Use full recovery if the two policies perform similarly, since it retains the original pickup behavior.
2. **Invulnerability and repeat hits.** Track the first accepted hit, rejected overlaps during recovery, the first eligible re-hit, and the first player-controlled movement after the hit. Test stationary contact, projectile chains, edge contacts, and intentional hazards in all four revisions. Measure active gameplay updates and elapsed time separately. If a repeatable encounter damages the player before a viable escape, test the smallest fix at the responsible collision or recovery path.
3. **Deodor Ant first.** Measure HP, phases, body and emergence collision, vulnerability openings, each supported attack's damage and cost, and repeated mixed-attack fight duration. Test password and campaign entry, clean inventory, depleted ammunition, and whether normal attacks or drops can finish the fight. Change the collision boundary, excessive drain, or excessive repetition only when the clean runs identify that specific problem. Test changes independently.
4. **Other bosses and controls.** Measure Hickboy, Revolta, Flyboy, and Boogermeister with the same method. Keep original phase logic and world progression. Review a collision, camera, landing, or power-up change only after reproducing a specific problem and measuring the five-HP baseline. Preserve native camera controls, protected-enemy behavior, and lethal hazards.

## Development and release gates

| Checkpoint | Work | Exit evidence |
| --- | --- | --- |
| CP01 | Validate exact dumps and maps. Capture clean cold boots, normal entries, passwords, levels, routes, and endings. Build separate USA and PAL Genesis baselines. | Hashes, emulator versions, actual stage/room graph, destination proof, recorded failures and reruns. |
| CP02 | Trace all health writers and readers, damage priority, hazards, capes, death, normal and special transitions. Locate HUD visibility, graphics upload schedule, and final cape-color selection. | Runtime watchpoints plus independent disassembly, ownership for code/data/VDP/PPU resources, diagnostic overlay. Keep stage resets, sewers, bosses, and returns separate. |
| CP03 | Implement H first as a guarded development build. Add the heart meter and pickup art, standard cape presentation, and a read-only interface for logical HP and capacity. | Clean vs H deterministic gameplay parity, native status and pause behavior, no stale drawing, no audio or rendering-budget regression. Confirm temporary hit flash. |
| CP04 | Add optional V at a verified presentation path. Preserve gameplay, animation timing, fades, and invulnerability cues. | H vs HV deterministic parity and verified cape-only visual differences across regions, stages, and player states. |
| CP05 | Build R alone with the five-HP-only baseline. Compare healing policies and evaluate measured changes one at a time. | Complete health-state transitions, boss and attack measurements, a documented decision for every proposed edit, and tests for combined same-frame events. |
| CP06 | Compose all clean and add-on routes with disjoint edits and the checksum finalizer. Keep H and V read-only with respect to gameplay. Reserve a versioned descriptor for R only if tracing proves one is needed. | Internal and independent Floating IPS BPS round-trips, wrong-source rejection, and identical target SHA-256 for both install orders. For Genesis Password SRAM, inspect the third-party patch footprint after locating Redone ownership, then use an actual diff and runtime saves, resets, loads, and power cycles. |
| CP07 | Fully play through each supported state and revision. Exercise world-start recovery, pause/quit/password, all campaign and secret routes, 30-plunger bonus, sewer repeats, camera inputs, and both credits paths where present. | Two independent emulators per console where feasible, with full-campaign results and selected cross-core reproductions. Independently test the alleged SNES warm-new-game HUD leak, sewer duplication, and interactive credits. Hardware is recorded separately if available. |
| CP08 | Produce a Genesis ZIP and an SNES ZIP, each with separate USA and Europe folders. Include BPS patches, original patch source, README credited to RetchERezzed, exact CRC32/SHA-256, and QA evidence. | All mandatory tests passed on the shipping hashes. Verify the archive contents contain only patches, original source, and documentation. |

## Evidence at the planning checkpoint

The separate Development QA report records the subsequent boss, status-toggle, palette, and HUD-transfer trials.

- Verified all handoff checksum entries and matched the standalone master design to the archived copy. The original guard suite passed. The regional build matrix has a separate Genesis Europe identity and manifest set. It rejects swapped Genesis inputs and pending manifests before producing patch files.
- All three release bases reached Flatulent Swamps Level 1 from cold boot using controller input. Genesis Plus GX and BlastEm independently reproduced 2 → 1 health on both Genesis revisions. Mesen and Snes9x independently reproduced it on SNES USA. This covers one early gameplay route on clean images.
- Program-counter traces identify the Genesis USA normal-start word write at `007FD8` and the European write at `00800E`. The observed hit path wrote the player word at `FF1A3E` from `003780` in both. These results do not cover all writers or prove interchangeable regional hook ranges.
- Mesen captured the SNES two-byte normal initialization at `00:0EF8–0EF9`, a mirror of WRAM `7E:0EF8–0EF9`. The observed damage store is `C0:1147`. The callback reported `C0:114A` after decoding that store, while the execution breakpoint recorded its start at `C0:1147`.
- SNES pause and opening the options menu were observed. Status off/on, full cape palette ownership, bonus HP, resets outside the initial stage, boss fights, and full campaigns remain unverified. Hardware, third-party compatibility, and patched-ROM QA have not run. The attempted BizHawk 2.8 bus callbacks did not register. Frame polling worked, and the independent Genesis execution/write trace was captured using Genesis Plus GX's native CPU hook.

| Target | CRC32 | SHA-1 | SHA-256 | Mapping and header |
| --- | --- | --- | --- | --- |
| Genesis USA | `1A7A2BEC` | `bb1d23ca4c48d37bf3170d320cc30bfbc2acdfff` | `60750de4ba7f07ee4c8d2bb01ff4b0b5555736d35865bd2d33b34631328954c9` | 3 MiB flat ROM, region U, internal checksum `8BD9` |
| Genesis Europe | `DBC4340C` | `4fd33eeaf1e804d005793a6e1185122fd7e9a751` | `17ab05924cca35495bbb67d9f748f44cc47bf4bddfd0640ebad72f9188f56c38` | 3 MiB flat ROM, region E, internal checksum `DFAE` |
| SNES USA | `1899AAFF` | `aa6afbec0c111943df266f93143aa1082659070e` | `8f131182b286bd87f12cf4f00453336538ce690d0e1f0972ac0be98df4d48987` | 3 MiB FastROM HiROM, map byte `31`, internal checksum `EFAF`. The input archive's 512-byte copier prefix was removed from the private working copy. |

The attached SNES Europe dump matched its independent identity after copier-prefix removal. Its headerless HiROM CRC32 is `4328BD1B`, SHA-1 is `d8c904ead121d4d8d46dc4495e3fd2b2a91b7b62`, SHA-256 is `a73c8864743dd64a61d756ebe001a1244d6ae387621a46f9da4421d061c6b7ac`. The four target dumps and all raw captures remain private.

The latest [release-gate audit](Boogerman_Redone_v1.0_Audit.md) records six Genesis USA campaign passes, separate Genesis PAL and SNES route checks, and the remaining checks for CP07 and CP08.
