# Testing The Current Solarus Slice

Run the prototype quest with normal desktop audio:

```sh
solarus-run data
```

Run it in a container or environment without an audio device:

```sh
./run-solarus.sh
```

The current slice should start directly on `maps/dink/001`, showing Dink's
converted base walking/idle sprite on a converted Dink tileset. The visible
Dink sprite is an 8-direction custom visual follower; the built-in Solarus hero
still handles movement and collision underneath.

Regenerate the Dink sequence inventory:

```sh
tools/parse_dink_ini.py
```

Regenerate the first hero sprite:

```sh
tools/convert_hero_sprite.py
```

Regenerate the first Dink tileset:

```sh
tools/convert_tileset.py
```

The first converted tileset normalizes Dink's 50x50 tiles to 48x48 so generated
tile and wall dimensions stay aligned to Solarus' 8-pixel entity rules.

Regenerate the first fireball sprite:

```sh
tools/convert_fireball_sprite.py
```

Regenerate the first prop sprites:

```sh
tools/convert_prop_sprites.py
```

Regenerate the Dink map report and screen 001 Solarus background/map data:

```sh
tools/inspect_dink_map.py
tools/convert_dink_map.py 1
```

The map converter reads FreeDink's 12x8 background tile references, `Hard.dat`
background masks, and editor-sprite hardboxes. It writes static placements as
standard Solarus map data: `wall{}` entities for collision and
`custom_entity{}` entities for visible editor sprites. Those entities are
visible in Solarus Editor. Sprite hardboxes are adjusted to Solarus' 8-pixel
entity size rules before becoming wall entities. Original Dink editor sprite
placements remain Solarus entities, including no-hit backdrop pieces. Visible
furniture/NPC/player sprites are ordered by `scripts/dink/depth.lua`.

Generated parity tables and inspection output belong under `reports/`; the
runtime quest under `data/` should not load `reference/freedink-data/` or
generated Lua placement tables.

Press `Space` on the prototype map to spawn the current fireball aiming test.
The projectile uses the tracked Dink 8-way facing direction rather than Solarus'
built-in 4-way hero direction.

Prototype map controls:

- `Space`: spawn a test fireball.
- `I` or the Solarus pause command: toggle the prototype inventory view.
- `S`: temporarily set Dink's strength to 4 for debug testing.

Speech is drawn above the speaking character in a Dink-style overlay with a
semi-transparent dark background instead of using Solarus' built-in dialog box.
`say()` is non-blocking; `say_stop()` freezes the hero until the speech clears,
matching the original DinkC distinction.

The quest is currently declared as Solarus `2.1` in `data/quest.dat`, and
`solarus-run --version` should report Solarus 2.1.x. In a headless environment,
`./run-solarus.sh` can still fail before the window opens if OpenGL is not
available; this is an environment/display limitation rather than a quest load
error.
