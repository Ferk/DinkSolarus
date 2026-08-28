# Dinkarus Porting Plan

Dinkarus is intended to be a Solarus-native remake/port of Dink Smallwood.
`reference/freedink-data/` and `reference/freedink-108.4/` are reference input
only. The runtime quest lives in `data/` and should not depend on loading
original Dink engine files directly.

## Viability

This is viable, but it is a remake-level port rather than an emulator-style port.
Solarus gives us maps, entities, sprites, items, enemies, savegames, input, audio,
dialogs, and Lua scripting. Dink Smallwood gives us a different runtime model:
DinkC scripts, numbered sprite sequences from `Dink.ini`, 768x600 screen maps,
hardness data, editor sprites, and engine-specific globals.

The practical path is to convert what is structural and rewrite what is behavioral:

- Convert or recreate maps into `data/maps/**/*.dat` and `data/maps/**/*.lua`.
- Convert tiles and sprite frames into Solarus PNG sheets plus `.dat` descriptors.
- Rewrite DinkC scripts as Lua modules, map scripts, enemy scripts, item scripts,
  or custom entities depending on behavior.
- Preserve game state as explicit Lua save values instead of DinkC globals.
- Keep a conversion report for every original script and map so parity can be
  tracked without shipping the original data files.

The current quest targets Solarus 2.1. This lets the port use the modern map
entity drawing API directly, but Dink's screens still need custom depth handling:
backdrop editor sprites are baked into generated background images, and visible
actors/furniture are sorted by Dink-style foot position in Lua.

## Solarus Layout

The quest root is `data/`, matching Solarus expectations:

- `quest.dat`: quest metadata and runtime size.
- `project_db.dat`: resources known to Solarus Editor and the engine.
- `main.lua`: boot entrypoint.
- `maps/`: Solarus map definitions and per-map Lua scripts.
- `tilesets/`: tile graphics definitions and collision grounds.
- `sprites/`: animation sets for hero, NPCs, effects, pickups, props.
- `entities/`: custom behavior that is not a built-in Solarus entity.
- `enemies/`: enemy breeds.
- `items/`: equipment and inventory.
- `languages/en/text/`: dialogs and strings.
- `sounds/`, `musics/`, `fonts/`, `logos/`, `shaders/`: standard resources.
- `scripts/dink/`: shared Lua systems that model Dink-like rules.

## Concept Mapping

| Dink concept | Solarus target |
| --- | --- |
| `Dink.ini` sequence numbers | Generated sprite manifests and Solarus sprite `.dat` files |
| DinkC globals / `&story` | Savegame values plus `scripts/dink/port_state.lua` helpers |
| Screen scripts like `S1-*.c` | `maps/dink/001.lua` and custom entities |
| Object scripts like barrels/signs | `entities/*.lua` or map-local helpers |
| Monsters | `enemies/*.lua` |
| Weapons/spells | `items/*.lua` plus custom projectiles/entities |
| `Map.dat` screens | Solarus map `.dat` files, likely one Dink screen per map initially |
| `Hard.dat` collision | Tileset ground properties plus map walls/custom blockers |

## Recommended Milestones

1. Make the Solarus shell boot reliably.
2. Build asset conversion tools for BMP/dir.ff sequences to PNG sheets.
3. Parse `Dink.ini` into a manifest of sequence ids, frame delays, origins, and hitboxes.
4. Decode or transcribe `Map.dat`/`Hard.dat` enough to generate one faithful outdoor screen.
5. Port core player feel: movement, talk/hit/use interactions, HP, gold, inventory.
6. Rewrite the first story screen scripts by hand into idiomatic Solarus Lua.
7. Expand screen-by-screen with parity notes and playtest loops.

## Open Technical Decisions

- Whether to keep one Solarus map per Dink screen or merge groups into larger maps.
- Whether to preserve the original 768x600 framing or adapt to a 640x480 Solarus quest.
- How much to reuse FreeDink replacement assets versus remaking art for consistency.
- Whether map conversion should be fully automated or assisted by Solarus Editor cleanup.

## Direction And Aiming Policy

Dink's movement and many sprite sets use keypad-style 8-way directions:
`6, 9, 8, 7, 4, 1, 2, 3`. Solarus' built-in hero remains 4-facing, so this
port keeps its own Dink-facing state and draws Dink through a custom 8-direction
visual layer.

For combat, preserve Dink gameplay direction first. The original fireball script
has no diagonal projectile art: it uses cardinal fireball sequences. However, it
does move diagonal fireballs diagonally with `sp_mx`/`sp_my` values like
`(+6, -2)` and `(-6, +2)`, while mapping Dink's casting animation back to a
cardinal direction. In this port, diagonal fireball gameplay should keep those
original movement ratios unless we intentionally rebalance combat later.
