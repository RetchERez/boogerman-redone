# Boogerman: Redone Health Bar Only preview

By RetchERezzed

This playable development build adds the labeled cape-icon health meter at the top center. Filled capes show current HP, outlines show missing HP, and the sparkle identifies the bonus slot. The player's cape stays red during normal play, and the original hit flash is retained. Health, damage, enemy behavior, and game rules use the original scale.

Apply the matching BPS with Floating IPS to the clean, uncompressed ROM for your console region. Use a headerless SNES dump. Apply one BPS to the clean ROM and save the result separately.

| Target | Clean CRC32 | Patched CRC32 | Patched SHA-256 |
| --- | --- | --- | --- |
| Genesis USA | `1A7A2BEC` | `924DE8BE` | `5ad245d0d16af06aaf9f6939a6f88fb6ecb45abc19d7a9a59e7bc6120e755a47` |
| Genesis Europe | `DBC4340C` | `F85912AA` | `948f72eb4d385ed8d95915363fa61a1cd56d853c75b47604ee74211afb273d53` |
| SNES USA | `1899AAFF` | `BF0BD25A` | `a2975a9e0949966d1a2b7c5421fc4b5163eb25331d5af5f00e77b13eca4b1506` |

- Genesis USA completed the original 77,500-frame Gens 11b campaign replay. Stage, tries, recovery, mucus, gas, and plunger samples matched clean. One HP sample at the Pus Palace 2 transition reached the new room's HP one frame earlier, and there were 20 differing internal tick samples and one raw boss-slot discrepancy.
- Both Genesis revisions showed the expected display and tile hashes on all 25 password destinations in Genesis Plus GX. A complete continuous PAL run remains pending.
- SNES Snes9x runs matched clean across all 2,200 frames of the cold-start input route. The Mesen warm restart showed full original health and a correctly initialized HUD after credits. The final boss was assisted in that test. A complete unassisted SNES campaign remains pending.
- Floating IPS applied each BPS independently and reproduced the exact patched hash above.

This archive supersedes the earlier Health Bar Only preview. Redone v1.0 Main and its Default Health Cape option are still in QA.
