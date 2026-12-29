# Three-sword set, version 2 (awaiting owner review)

Three original katanas for a three-sword fighter; not replicas of any character's swords. Version 1 was rejected (`renders/rejected/`).

| Sword | Colours | Guard | Temper line |
|---|---|---|---|
| Gullwake | navy, cream, gold | rounded hexagon | waves |
| Sunsplinter | orange, plum, gold | four-point star | zigzag |
| Kelpfang | teal, mint, steel | crescent | teeth |

- `ThreeSwordSet.blend` (Blender 5.2): scenes **1 Scale**, **2 Draw** (press Space), **3 Stance**, **4 Carried**.
- `source/r6/`: the project's own R6 rig exported from Studio (`TestClaude.obj`), shapes unchanged. Torso 2 x 1 x 2, limbs 1 x 1 x 2 studs.
- `export/*.glb`: per sword 4 meshes: sword, scabbard and an ink shell for each. `export/attachments.json`: grip, trail, belt and draw points.
- `source/build_all.sh` rebuilds, checks and renders everything.

## Using them
- 1 unit = 1 stud. Sword 4.65 long (blade 3.35, wrapped grip 1.2). Origin = centre of the grip, +Z = tip, +X = cutting edge (Blender axes).
- Held at the middle of the arm's end face, Roblox's usual grip point. Scabbards sit on the back, because hanging R6 arms cover the hips.
- Blade and scabbard share one arc: draw by turning the sword about `draw_centre` by `draw_degrees`, not in a straight line.
- Ink shells are inside out: keep them single-sided, with shadows and collision off.
- The hard light step exists only in Blender; the .glb files carry the flat colours.

## Checked in Blender
Closed meshes; no contact between sword and scabbard at 61 steps of each draw (ink shells not included); exports read back with the right size, facing and texture. Sword about 1,300 triangles, scabbard 2,800, ink shells 1,200-1,700 each.
Not checked: Studio import, the live rig and its animations, game lighting, mobile cost.
