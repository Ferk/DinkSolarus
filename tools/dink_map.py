#!/usr/bin/env python3
"""Helpers for reading classic Dink Smallwood map resources."""

from __future__ import annotations

import struct
from pathlib import Path
from typing import Any


DINK_ROOT = Path("reference/freedink-data/dink")
SEQUENCE_MANIFEST = Path("reports/dink_sequences.json")

DINK_HEADER_SIZE = 20
DINK_WORLD_LOCATIONS = 769

MAP_SCREEN_SIZE = 31280
SCREEN_NAME_SIZE = 20
TILE_REFS_PER_SCREEN = 97
TILE_REF_SIZE = 80
TILE_REFS_OFFSET = SCREEN_NAME_SIZE
UNUSED_VIEW_OFFSET = 7780
EDITOR_SPRITE_OFFSET = 8020
EDITOR_SPRITE_SIZE = 220
EDITOR_SPRITES_PER_SCREEN = 101
SCREEN_SCRIPT_OFFSET = 30204
SCREEN_SCRIPT_SIZE = 21

DINK_SCREEN_TILE_COLUMNS = 12
DINK_SCREEN_TILE_ROWS = 8
DINK_SCREEN_TILES = DINK_SCREEN_TILE_COLUMNS * DINK_SCREEN_TILE_ROWS
DINK_SOURCE_TILE_SIZE = 50
DINK_PLAY_LEFT = 20
DINK_PLAY_TOP = 0
DINK_RESOLUTION = (640, 480)

HARDNESS_TILES = 800
HARDNESS_MASK_SIZE = 51
HARDNESS_RECORD_SIZE = HARDNESS_MASK_SIZE * HARDNESS_MASK_SIZE + 1 + 2 + 4
HARDNESS_DEFAULTS_OFFSET = HARDNESS_TILES * HARDNESS_RECORD_SIZE
GFX_TILES_NB_SETS = 41
GFX_TILES_NB_SQUARES = 128 * (GFX_TILES_NB_SETS - 1) + DINK_SCREEN_TILES


def read_c_string(data: bytes) -> str:
    return data.split(b"\0", 1)[0].decode("ascii", "ignore")


def load_sequence_lookup(path: Path = SEQUENCE_MANIFEST) -> dict[int, dict[str, Any]]:
    if not path.exists():
        return {}

    import json

    data = json.loads(path.read_text(encoding="utf-8"))
    lookup: dict[int, dict[str, Any]] = {}
    for entry in data.get("sequence_loads", []):
        sequence_id = entry["sequence_id"]
        lookup.setdefault(sequence_id, {
            "raw": entry.get("raw", ""),
            "path_prefix": entry.get("path_prefix", ""),
            "frame_count": len(entry.get("frames", [])),
            "hardbox": entry.get("hardbox"),
        })
    return lookup


def parse_dink_dat(path: Path) -> dict[str, Any]:
    data = path.read_bytes()
    title = read_c_string(data[:DINK_HEADER_SIZE])
    locations = list(struct.unpack_from(f"<{DINK_WORLD_LOCATIONS}i", data, DINK_HEADER_SIZE))
    occupied = []

    for index, screen in enumerate(locations):
        if screen != 0:
            occupied.append({
                "location": index,
                "world_x": index % 32,
                "world_y": index // 32,
                "screen": screen,
            })

    return {
        "title": title,
        "locations": locations,
        "occupied": occupied,
    }


def parse_tile_ref(screen_data: bytes, index: int) -> dict[str, Any]:
    offset = TILE_REFS_OFFSET + index * TILE_REF_SIZE
    square_full_idx0 = struct.unpack_from("<i", screen_data, offset)[0]
    property_value = struct.unpack_from("<i", screen_data, offset + 4)[0]
    althard = struct.unpack_from("<i", screen_data, offset + 8)[0]
    tileset_index0 = square_full_idx0 // 128
    tile_square_index0 = square_full_idx0 % 128

    return {
        "index": index,
        "square_full_idx0": square_full_idx0,
        "tileset_index0": tileset_index0,
        "tile_square_index0": tile_square_index0,
        "property": property_value,
        "althard": althard,
    }


def parse_editor_sprite(screen_data: bytes, index: int, sequences: dict[int, dict[str, Any]]) -> dict[str, Any] | None:
    offset = EDITOR_SPRITE_OFFSET + index * EDITOR_SPRITE_SIZE
    x, y, sequence, frame, sprite_type, size = struct.unpack_from("<6i", screen_data, offset)
    active = screen_data[offset + 24]
    rotation, special, brain = struct.unpack_from("<3i", screen_data, offset + 28)
    script = read_c_string(screen_data[offset + 40:offset + 54])
    (
        speed,
        base_walk,
        base_idle,
        base_attack,
        base_hit,
        timing,
        queue,
        hard,
    ) = struct.unpack_from("<8i", screen_data, offset + 92)
    alt_left, alt_top, alt_right, alt_bottom = struct.unpack_from("<4i", screen_data, offset + 124)
    is_warp, warp_map, warp_x, warp_y, parm_seq = struct.unpack_from("<5i", screen_data, offset + 140)
    (
        base_die,
        gold,
        hitpoints,
        strength,
        defense,
        exp,
        sound,
        vision,
        nohit,
        touch_damage,
    ) = struct.unpack_from("<10i", screen_data, offset + 160)

    if active == 0 and sequence == 0 and script == "" and x == 0 and y == 0:
        return None

    return {
        "index": index,
        "active": active,
        "x": x,
        "y": y,
        "sequence": sequence,
        "frame": frame,
        "type": sprite_type,
        "size": size,
        "rotation": rotation,
        "special": special,
        "brain": brain,
        "script": script,
        "speed": speed,
        "base_walk": base_walk,
        "base_idle": base_idle,
        "base_attack": base_attack,
        "base_hit": base_hit,
        "timing": timing,
        "que": queue,
        "hard": hard,
        "alt": {
            "left": alt_left,
            "top": alt_top,
            "right": alt_right,
            "bottom": alt_bottom,
        },
        "is_warp": is_warp,
        "warp_map": warp_map,
        "warp_x": warp_x,
        "warp_y": warp_y,
        "parm_seq": parm_seq,
        "base_die": base_die,
        "gold": gold,
        "hitpoints": hitpoints,
        "strength": strength,
        "defense": defense,
        "exp": exp,
        "sound": sound,
        "vision": vision,
        "nohit": nohit,
        "touch_damage": touch_damage,
        "sequence_info": sequences.get(sequence, {}),
    }


def parse_screen(screen_data: bytes, screen_number: int, sequences: dict[int, dict[str, Any]]) -> dict[str, Any]:
    tile_refs = [parse_tile_ref(screen_data, index) for index in range(TILE_REFS_PER_SCREEN)]
    sprites = []

    for sprite_index in range(EDITOR_SPRITES_PER_SCREEN):
        sprite = parse_editor_sprite(screen_data, sprite_index, sequences)
        if sprite is not None:
            sprites.append(sprite)

    return {
        "screen": screen_number,
        "name": read_c_string(screen_data[:SCREEN_NAME_SIZE]),
        "tile_refs": tile_refs,
        "sprites": sprites,
        "script": read_c_string(screen_data[SCREEN_SCRIPT_OFFSET:SCREEN_SCRIPT_OFFSET + SCREEN_SCRIPT_SIZE]),
    }


def parse_map_dat(path: Path, sequences: dict[int, dict[str, Any]]) -> list[dict[str, Any]]:
    data = path.read_bytes()
    screen_count = len(data) // MAP_SCREEN_SIZE
    screens = []

    for screen_index in range(screen_count):
        start = screen_index * MAP_SCREEN_SIZE
        screen_data = data[start:start + MAP_SCREEN_SIZE]
        screen = parse_screen(screen_data, screen_index + 1, sequences)

        has_tiles = any(tile["square_full_idx0"] != 0 or tile["althard"] != 0 for tile in screen["tile_refs"][:DINK_SCREEN_TILES])
        has_sprites = len(screen["sprites"]) > 0
        if has_tiles or has_sprites or screen["script"] != "":
            screens.append(screen)

    return screens


def parse_hard_dat(path: Path) -> dict[str, Any]:
    data = path.read_bytes()
    defaults = list(struct.unpack_from(f"<{GFX_TILES_NB_SQUARES}i", data, HARDNESS_DEFAULTS_OFFSET))
    return {
        "record_size": HARDNESS_RECORD_SIZE,
        "records": HARDNESS_TILES,
        "bytes": len(data),
        "default_hardness": defaults,
    }


def get_hardness_mask(hard_data: bytes, hard_index: int) -> bytes:
    if hard_index < 0 or hard_index >= HARDNESS_TILES:
        return b""

    offset = hard_index * HARDNESS_RECORD_SIZE
    return hard_data[offset:offset + HARDNESS_MASK_SIZE * HARDNESS_MASK_SIZE]
