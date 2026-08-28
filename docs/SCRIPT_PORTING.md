# DinkC to Lua Rewrite Guide

The port should not embed a DinkC interpreter. Each script should be rewritten
into the Solarus layer that owns the behavior.

## Rewrite Targets

- Screen setup and local story logic: `maps/dink/<screen>.lua`.
- Reusable prop behavior: `entities/<name>.lua`.
- Combat actors: `enemies/<breed>.lua`.
- Inventory and spells: `items/<item>.lua`.
- Global startup and shared state: `scripts/dink/*.lua`.

## Translation Notes

- DinkC procedures such as `main`, `talk`, `hit`, `touch`, and `die` become Solarus
  callbacks on maps, entities, NPCs, enemies, or items.
- DinkC globals should be renamed into explicit save values or local module state.
- Timers and delayed behavior should use `sol.timer`.
- Sprite sequence changes should become Solarus sprite animations.
- Script side effects should be tested with small playable scenarios before bulk porting.

## Tracking Fields

For every original script, track:

- Original path.
- Lua target path.
- Port status: `not_started`, `stubbed`, `ported`, `verified`.
- Required assets.
- Notes about behavior that differs from Dink.

## First Ported Script

- Original: `reference/freedink-data/dink/Story/S1-ROC.c`
- Lua target: `data/scripts/dink/s1_roc.lua`
- Asset target: `data/sprites/props/rock.dat`
- Status: prototype ported
- Notes: `talk` is mapped to Solarus interaction dialogs. The script now binds
  to `s1_roc` and `s1_roc_hardbox` entities that must be placed in the map
  `.dat`; the Dink-style push/control layer is still being built.
