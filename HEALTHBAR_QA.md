# Boogerman: Redone | Healthbar Only development builds

By RetchERezzed

These three playable BPS builds add an **HP** label and original cape-shaped slots at the top center, between the ammo meters. Filled capes show remaining hits. An outlined cape shows missing health. The marked third slot represents the extra hit earned by picking up a red cape at full health. The player cape stays red between hits and keeps the original temporary hit flash. Original health, damage, and ammo rules remain in effect.

## Apply the patch

Apply one BPS to the matching clean, headerless cartridge dump. On SNES, the supplied `.smc` archive contains a 512-byte copier prefix. Use a separate headerless copy and check its CRC32 before patching. Leave the original archive intact.

| Target | Clean CRC32 | Patched CRC32 | Patched ROM SHA-256 |
| --- | --- | --- | --- |
| Genesis USA | `1A7A2BEC` | `EC3EBFF7` | `054747bdb214f9917a41b44e4f7ee215ec08c88c933f07baf6d8d0e2e95ab4de` |
| Genesis Europe | `DBC4340C` | `CB8AFFF8` | `176ceb47902f669323f12ce7ad65645421a070b2c3a41373c2d02757cdd76511` |
| SNES USA | `1899AAFF` | `9290BAFC` | `43c9bc3eeb13e515522803ac804d30a904e164a6f66c44af9648367a10b5808f` |

## Top-center cape HUD verification

- Genesis USA and Europe reached all 25 password destinations per region with the four expected sprites at their intended coordinates. The five original graphics tiles matched their expected hashes in VRAM at every destination tested. The stage-1 2,200-frame runs matched all compared fields for USA on Genesis Plus GX and Europe on BlastEm. USA on BlastEm differed on frames 1158, 1451 and 1887. Europe on Genesis Plus GX differed on frame 1103. These differences remain open for this build. The earlier Genesis BlastEm investigation found the CPU sampled at different points in native actor processing on frame 1887.
- SNES USA showed the expected 2 HP display at all 25 password destinations. Snes9x matched all 2,200 sampled frames of the clean first-stage route. Mesen verified that disabling Status clears the new HUD in gameplay and enabling Status restores it. All 92 recorded Mesen Deodor Ant changes matched the clean run with power-on RAM fixed to `AllZeros`.
- The exact revised BPS files applied with Floating IPS to their expected ROM SHA-256 values. Wrong clean sources were rejected. These records cover entry and first-stage checks. They do not establish full-campaign parity or hardware timing.
- A Genesis USA Gens 11b campaign replay found a reproducible timing regression in Swamps 2. The first measured difference was a gas pickup three frames later than in the stock run under the same recorded controls. The second render hook at `0007D6` was the source in isolated tests. This remains an open release issue for the current Genesis HUD preview.

## Earlier development baselines

- **Genesis USA and Europe.** The 2,200-frame cold-boot and first-stage tests ran on Genesis Plus GX 1.7.4 and BlastEm 1.0.1-pre. In Genesis Plus GX, both patch revisions matched the clean sampled health, timer, stage, packed resources, and actor data on all frames. The Europe build also matched on all sampled frames in BlastEm. USA BlastEm differed on one byte of actor storage at `FF1A6D` on frame 1887, then matched again from 1888. The health, timer, stage, and resource samples matched throughout. The actor difference remains open for release QA.
- **Genesis display and boss.** In both regions, the readout was visible in the first stage, hid with the native Status option, and returned when Status was re-enabled. Both Deodor Ant password runs matched the clean player health, boss health, mucus, and gas samples through the observed hit and death sequence. The monitored first-stage HUD band peaked at 8 sprites and 120 pixels, below the H40 limits. The assisted bonus fixture held the cape-color entries fixed in both revisions. Both native hit-flash colors continued alternating during ordinary recovery.
- **SNES.** The Snes9x 1.63 clean and patched 2,200-frame runs matched every sampled health, timer, tries, score, plunger, ammo, power-up, and actor record. Mesen 2.2.1 verified Status off and on, the three-pip display in an assisted bonus-health fixture, and password entry for all five bosses. The Deodor Ant trace matched the clean run through the observed boss HP change, player recovery, and death. The assisted bonus-health fixture checked presentation after setting the documented native bonus state, separate from ordinary pickup coverage.
- **BPS integrity.** The builder checked each clean revision and exact stock hook bytes. Its development mode produced three exact-source BPS files from the reviewed candidates. Floating IPS independently applied each BPS and reproduced the exact tested target. Wrong-source inputs were rejected. The source archive contains original patch code and build tools. No cartridge images, captured game assets, or private emulator states are included.
- **Stage entry coverage.** Each patched revision reached all 20 regular stages and five boss arenas by password. The SNES Boogerville 4 password is Abdominal Sewer Man, Boogerman, Scab Creature. Visual HUD checks at the destinations covered both Genesis revisions and SNES. These were stage-entry checks, separate from a continuous campaign.

## Failures and reruns

- The first SNES in-ROM candidate updated the status shadow in the gameplay loop. It changed the Snes9x timer trace and missed the scripted options inputs in Mesen. Moving the update into the native NMI score transfer and keeping the damage-flash path unchanged resolved those failures on rerun.
- Earlier Genesis trials changed timing during the PAL title and story route. The final build branches directly to the original red palette path for settled critical health and leaves the native hit-flash path intact. The two Genesis render passes are hooked separately. The final PAL rerun matched the compared clean fields exactly on both cores.
- The first full Genesis password sweep found that Boogermeister's arena used other bits in the same state byte as the pause flag. The earlier condition hid the health bar throughout that fight. The current condition checks just the pause bit. The full 25-destination sweep reran on both revisions, and the native sprite table contained all three expected pips in the final arena.
- Follow-up BlastEm trials isolated the USA actor difference to the second render hook at `0007D6`. Both cape hooks and the first render hook matched the clean run when tested independently. In SNES Mesen trials with randomized initial RAM, the Deodor Ant ordinary shot route showed a one-frame offset between clean and H. Retesting both with Mesen's `AllZeros` RAM setting matched all 92 recorded changes, including frame numbers. The same route matched all 1,100 sampled frames in Snes9x. The earlier SNES depletion route matched all 301 recorded changes including frame numbers. The Genesis USA actor difference remains open.

## Genesis USA Password SRAM compatibility

The published archive contained an IPS patch. Static inspection found ten write records. Applying the IPS to the verified clean USA dump and comparing each changed byte against Healthbar Only found no shared edits when the internal checksum was excluded. A private combined build recalculated that checksum. Genesis Plus GX and BlastEm exposed no cartridge save RAM for either the SRAM-only build or the combined build, so the planned password save and cold-reload check could not run. Runtime compatibility remains unverified.

These are Healthbar Only development patches. Full campaigns, all normal and special transitions, worst-case rendering, hardware, and third-party compatibility remain open. Visual Cape, Rebalance, and the v1.0 install routes still require separate development and validation.

See [the later renderer and campaign audit](Boogerman_Redone_v1.0_Audit.md) for the separately tested private builds. The BPS files in this development package retain the original development renderer and the identities above.
