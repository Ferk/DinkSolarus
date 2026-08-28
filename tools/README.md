# Conversion Tools

This directory is reserved for one-shot and repeatable conversion helpers.

Available tools:

- `parse_dink_ini.py`: read `reference/freedink-data/dink/Dink.ini` and emit
  `reports/dink_sequences.json` plus a Markdown summary.
- `convert_hero_sprite.py`: extract Dink's base idle/walk frames from `dir.ff`
  and emit a first Solarus-compatible `hero/tunic1` sprite.
- `convert_tileset.py`: convert `Tiles/Ts01.bmp` into a first Solarus tileset
  using Dink's 50x50 tile grid.
- `convert_prop_sprites.py`: extract first static prop sprites used by hand
  script ports, currently Dink sequence 95 rocks.
- `inspect_dink_map.py`: decode `Dink.dat`, `Map.dat`, and `Hard.dat` using
  the FreeDink screen layout and write `reports/dink_maps.json`.
- `convert_dink_map.py`: render a Dink screen's 12x8 tile references into a
  Solarus background tileset, regenerate the matching map `.dat` with standard
  Solarus `wall{}` and `custom_entity{}` placement, and emit report-only parity
  tables for editor sprites and coarse hardness rectangles.

Planned tools:

- `convert_sprites`: generalize sprite sheet generation beyond the first hero slice.
- `emit_solarus_maps`: scale the one-screen emitter to batches of adjacent maps.

Generated runtime output belongs under `data/`. Intermediate reports should go under
`reports/` once we start bulk conversion.
