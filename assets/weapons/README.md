# Basic weapons: katana and flintlock

Plain starter weapons in the project's clean cel style. Generic designs, not taken from any character. Blender only; **not yet imported into Studio**. Awaiting owner review.

| | Katana | Flintlock |
|---|---|---|
| Size (studs) | 4.65 long, 3.47 scabbard | 2.26 long, 1.07 high |
| Triangles, without ink | 1,398 + scabbard 2,796 | 3,684 for all four parts |
| Ink shell triangles | 1,394 + 1,706 | 3,638 |
| Moving parts | draws from the scabbard | hammer, frizzen (striking steel), trigger |
| Texture | 1024 × 1024 | 1024 × 1024 |

- `BasicWeapons.blend`: scenes `1 Scale`, `2 Held`, `3 Aim`, `4 Carried`, `5 Fire` (60 frames at 24 fps: trigger, hammer falls, steel opens, recoil, re-cock).
- `export/`: one `.glb` per weapon. Each moving part is a separate mesh with its origin on its pivot; ink shells are separate meshes too.
- `export/attachments.json`: grip, muzzle, powder pan, trail points, pivots and turning angles, and the katana's draw arc.
- `renders/`: evidence. `source/r6/` is a copy of the project's R6 rig.
- Rebuild: `sh source/build.sh` (about 15 seconds). `source/kit.py` holds the shared cel, ink and rig code; `source/basic.py` holds the two weapons.

The gun is called "Flintlock" in files because "Pistol" is already the name of the rubber punch.

## Checked in Blender
Closed meshes; no contact while drawing the katana (61 steps); no contact between hammer and steel, or hammer and body, at every quarter frame of the fire animation; exports read back with correct sizes, pivots and textures. Ink shells are not part of the contact tests.

## Not checked
Studio import, the live rig and its animations, game lighting, mobile cost. There is no script, damage, ammunition, sound, muzzle flash or animation in the game yet.
