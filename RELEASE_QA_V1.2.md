# Boogerman: Redone v1.2 Genesis QA

By RetchERezzed

The RetroGameTalk screenshot matched an old v1.0 GIF frame exactly. The matching v1.1 frame shows both hearts. v1.2 increases the visible heart artwork at the top center of the screen. Red hearts show normal health and a gold heart marks the earned bonus.

Both Genesis regions and both cape editions change exactly 40 graphics bytes plus the native checksum. The HUD still uses the two v1.1 tiles and existing sprite slots. The health pickup artwork and gameplay rules are carried forward from v1.1.

| Check | Result |
| --- | --- |
| Genesis Plus GX, both regions and both editions | All 100 password checks passed. The destination, HP, sprite entries, HUD art and pickup tiles matched. |
| Genesis Plus GX, Deodor Ant in Main | Exact HUD and pickup tiles in 161 live USA samples and 164 live Europe samples. Both one- and two-heart states observed. |
| Gens 11b, Genesis USA, both editions | All 77,500 sampled frames per edition matched v1.1. Both replays reached the ending. |
| Gens 11b, Genesis Europe, both editions | All 18,500 sampled frames per edition matched v1.1. This covered a partial campaign route. |
| Genesis GIF | Three four-second scenes at 640 by 448. The red heart pixels were verified in all 60 encoded frames against the emulator captures. |

SNES v1.0 remains the current Super Nintendo version. Hardware was unavailable.
