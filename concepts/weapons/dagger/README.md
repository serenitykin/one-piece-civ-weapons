# Pirate dagger concept (starter weapon)

Version 2 approved by the owner, 2026-12-29. Game model: `assets/dagger/`.

- A plain sailor's knife in the flintlock's colours: straight back, clipped point, flat iron guard cut square, flat wooden handle with a hooked butt, two brass rivets, three turns of rope.
- About 2.6 studs long (blade 1.6); the cutlass is 4.1, an R6 arm 2. About 1,400 triangles without ink, closed, nothing inside out.
- Version 1 was rejected (`renders/v1_rejected.jpg`): skull, ring, ribbon, ball ends, ribbed grip and a bulging leaf blade. Too decorated for a starter weapon, and the shape looked rude.
- `renders/`: side, angle, hilt, hero (in hand), scale (next to the approved cutlass), exported_other_side (the game file).
- Rebuild: `blender -b --factory-startup -P source/dagger.py -- side,angle,hero,scale`.
