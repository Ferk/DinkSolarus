#!/usr/bin/env python3
"""Inspect Dink Smallwood Dink.dat/Map.dat/Hard.dat into structured JSON."""

from __future__ import annotations

import json
from pathlib import Path

from dink_map import (
    DINK_ROOT,
    DINK_SCREEN_TILES,
    EDITOR_SPRITE_OFFSET,
    EDITOR_SPRITE_SIZE,
    EDITOR_SPRITES_PER_SCREEN,
    HARDNESS_RECORD_SIZE,
    HARDNESS_TILES,
    MAP_SCREEN_SIZE,
    SCREEN_SCRIPT_OFFSET,
    TILE_REF_SIZE,
    TILE_REFS_OFFSET,
    TILE_REFS_PER_SCREEN,
    load_sequence_lookup,
    parse_dink_dat,
    parse_hard_dat,
    parse_map_dat,
)


REPORT_PATH = Path("reports/dink_maps.json")


def main() -> None:
    sequences = load_sequence_lookup()
    report = {
        "format": {
            "map_screen_size": MAP_SCREEN_SIZE,
            "tile_refs_offset": TILE_REFS_OFFSET,
            "tile_ref_size": TILE_REF_SIZE,
            "tile_refs_per_screen": TILE_REFS_PER_SCREEN,
            "visible_tile_refs_per_screen": DINK_SCREEN_TILES,
            "editor_sprite_offset": EDITOR_SPRITE_OFFSET,
            "editor_sprite_size": EDITOR_SPRITE_SIZE,
            "editor_sprites_per_screen": EDITOR_SPRITES_PER_SCREEN,
            "screen_script_offset": SCREEN_SCRIPT_OFFSET,
            "hardness_record_size": HARDNESS_RECORD_SIZE,
            "hardness_tiles": HARDNESS_TILES,
        },
        "dink": parse_dink_dat(DINK_ROOT / "Dink.dat"),
        "hard": parse_hard_dat(DINK_ROOT / "Hard.dat"),
        "screens": parse_map_dat(DINK_ROOT / "Map.dat", sequences),
    }

    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"Wrote {REPORT_PATH}")
    print(f"Screens with data: {len(report['screens'])}")
    print(f"Occupied world locations: {len(report['dink']['occupied'])}")


if __name__ == "__main__":
    main()
