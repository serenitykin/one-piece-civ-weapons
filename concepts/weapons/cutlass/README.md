# Cutlass concept (starter weapon)

Version 2 approved by the owner, 2026-12-28. Game model: `assets/cutlass/` (jobs `export`, `check`). Not uploaded yet.

- Original design in the flintlock's style and colours: broad curved blade with a clipped point, sheet-metal cup, brass rim and knuckle bow, wooden grip with a sailor's lashing, round brass pommel.
- Version 2: 4.1 studs long (blade 2.8 beyond the collar); an R6 arm is 2 studs. Version 1 was 3.1 and the owner said it "looks like a midget" (`renders/scale_v1_too_short.jpg`). About 6,000 triangles without ink.
- `renders/`: side, angle, hilt, hero (in hand with the flintlock), back (from behind), scale.
- Rebuild: `blender -b --factory-startup -P source/cutlass.py -- side,angle,hilt,hero,back,scale`. Uses the cel code of `assets/flintlock/source/flintlock.py`.
- Held with the edge forward the blade is a thin line from behind. Choose a carrying pose that shows its side.

References looked at, none copied or stored: the Sword page of the One Piece Wiki, the Sailor Cutlass on the Sea of Thieves Wiki.
