# Flintlock (starter weapon)

Original design with One Piece's chunky, inked look and a hint of Sea of Thieves. Uploaded 2026-12-28, owned by the group: asset 75592698451964. `source/build_tool.luau` turns the import (`ServerStorage.FlintlockImport`) into `ReplicatedStorage.Weapons.FlintlockTool`, which the server gives to every player.

- 2.58 studs long in the file, 1.86 in the game (`SCALE` in `source/build_tool.luau`; the owner found full size too big for the hand). 9,608 triangles for all four parts, plus 9,480 for the separate ink shells. One 1024 x 1024 texture.
- Four parts: gun, hammer, frizzen (the steel the flint strikes) and trigger. Each has its origin on its pivot.
- `Flintlock.blend`: scenes `1 Gun`, `2 Scale`, `3 Ready`, `4 Aim`, `5 Fire` (60 frames, 24 per second).
- `export/Flintlock.glb`, `export/attachments.json` (grip, muzzle, pan, pivots, angles), `export/report.json` (checks).
- `renders/`: evidence. `lock_1` to `lock_3` are drawings of the lock-on ring, not game captures.
- Rebuild: `sh source/build.sh`. It uses the shared cel and rig code in `assets/weapons/source/kit.py`.

How it shoots is in `src/Weapons/Flintlock.luau`.

References looked at, none copied or stored here: the flintlock diagram on the One Piece Wiki, and pictures of Sea of Thieves pistols.
