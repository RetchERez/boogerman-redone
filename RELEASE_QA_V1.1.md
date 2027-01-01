# Boogerman: Redone v1.1 Genesis QA

By RetchERezzed

## Fix

In v1.0, Genesis continued tracking HP and submitting the HUD sprites when scene graphics overwrote their tile data. This reproduced on the Deodor Ant frame shown in the release GIF. The heart pickup tiles were exposed to the same overwrite. v1.1 places the HUD art in two separate tiles and changes the pickup artwork in the native stage resource, retaining the original loader and actor. Only the nine pickup tiles change in the decoded resource. Both builds retain the original damage, recovery, and difficulty rules.

## Runtime checks

| Check | Result |
| --- | --- |
| Genesis Plus GX, exact v1.1 Main and Default Health Cape in USA and Europe | All 100 password destination checks passed. Each verified the destination, HP, HUD sprite entries, heart tiles and pickup tiles. |
| Genesis Plus GX, Deodor Ant combat with normal inputs | Heart and pickup tiles remained exact throughout 161 live samples per USA edition and 164 per Europe edition. Both one- and two-hit states observed. |
| Gens 11b, Genesis USA, both editions | Both 77,500-frame inputs reached the ending. Sampled health, lives, recovery, ammo, plungers, boss state and progression matched the corresponding v1.0 edition. The game tick alone differed in 19 Main samples and 12 Default Health Cape samples. |
| Gens 11b, Genesis USA Main graphics along the replay | All 279 VRAM snapshots retained the expected HUD art, including the exact frame with missing hearts in v1.0. |
| Gens 11b, Genesis Europe, both editions | All sampled fields matched their controls over 18,500 frames. Later areas were covered by the password checks. |
| Mesen, existing SNES USA and Europe v1.0 editions | The affected boss scenario retained correct graphics data in 235 samples per USA edition and 240 per Europe edition. The HUD had brief blank or delayed tile updates at the original stage entry or hit transitions. SNES retains its v1.0 patches. |

## Reruns and coverage

CPU and DMA pickup overlays restored the art but caused the Genesis USA input replay to diverge. The final native resource change passed the replay comparison. The European replay is a partial route. Tests sampled the HUD in both Genesis emulators. No hardware testing was performed.
