# One Piece Civ: Weapons

Weapon models and scripts for the game. Moved out of the `one-piece-civ` repo on 2026-12-29; older history is there, up to commit 4d30f91.

| Weapon | Status | Game model | Concept and source |
| --- | --- | --- | --- |
| Pirate dagger | approved, model only | `assets/dagger/` | `concepts/weapons/dagger/` |
| Cutlass | approved | `assets/cutlass/` | `concepts/weapons/cutlass/` |
| Flintlock | approved | `assets/flintlock/` | `assets/flintlock/source/` |
| First katana and flintlock | rejected look | `assets/weapons/` | `source/kit.py` there is the shared cel code the others use |
| Three-sword set | parked | `assets/katanas/` | `assets/katanas/source/` |

`src/` holds the cutlass and flintlock scripts. They are copied into Studio by hand; nothing syncs them. The cutlass in Studio has a newer, unfinished movement test that is not in here.

Keep the folder layout: the sources find each other by relative path.
