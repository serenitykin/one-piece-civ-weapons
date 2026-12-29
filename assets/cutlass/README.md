# Cutlass (starter weapon)

Approved look, 4.1 studs long. The editable source is `concepts/weapons/cutlass/`.

- `export/Cutlass.glb`: hilt, blade and two ink shells, 12,059 triangles. `export/attachments.json`: grip, blade line. `textures/`: the two paintings.
- Uploaded 2026-12-28, owned by the group: asset 109354342662226. `source/build_tool.luau` turns the import (`ServerStorage.CutlassImport`) into `ReplicatedStorage.Weapons.CutlassTool`, which the server gives to every player.
- `studio/`: pictures from playing. `in_hand_*` show the real sword; `combo_side` and `jumping_runner` were taken with a plain stand-in.

How it fights is in `src/Weapons/Cutlass.luau`.
