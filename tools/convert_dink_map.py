#!/usr/bin/env python3
"""Emit a first Solarus map from FreeDink Map.dat/Hard.dat data."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from PIL import Image

from convert_hero_sprite import load_sequence_lookup as load_full_sequence_lookup
from convert_hero_sprite import load_virtual_bmp
from dink_map import (
    DINK_PLAY_LEFT,
    DINK_PLAY_TOP,
    DINK_RESOLUTION,
    DINK_ROOT,
    DINK_SCREEN_TILE_COLUMNS,
    DINK_SCREEN_TILE_ROWS,
    DINK_SCREEN_TILES,
    DINK_SOURCE_TILE_SIZE,
    GFX_TILES_NB_SQUARES,
    HARDNESS_DEFAULTS_OFFSET,
    HARDNESS_MASK_SIZE,
    MAP_SCREEN_SIZE,
    TILE_REFS_PER_SCREEN,
    get_hardness_mask,
    load_sequence_lookup,
    parse_screen,
)


OUT_MAP_DIR = Path("data/maps/dink")
OUT_TILESET_DIR = Path("data/tilesets")
OUT_REPORT_DIR = Path("reports")
PROJECT_DB = Path("data/project_db.dat")

BURN_STATE_SEQUENCES = {70, 155, 156, 157, 158, 161, 165, 355, 427}
SCRIPT_HANDLED_VISUALS = {"s1-h1-m", "s1-sack"}


def find_tile_sheet(tileset_index0: int) -> Path | None:
    tileset_number = tileset_index0 + 1
    names = [
        f"Ts{tileset_number:02d}.bmp",
        f"ts{tileset_number:02d}.bmp",
        f"TS{tileset_number:02d}.BMP",
        f"ts{tileset_number:02d}.BMP",
    ]
    for name in names:
        path = DINK_ROOT / "Tiles" / name
        if path.exists():
            return path

    for path in (DINK_ROOT / "Tiles").iterdir():
        if path.name.lower() == f"ts{tileset_number:02d}.bmp":
            return path
    return None


def load_tile_sheet_cache() -> dict[int, Image.Image]:
    cache: dict[int, Image.Image] = {}
    for tileset_index0 in range(41):
        path = find_tile_sheet(tileset_index0)
        if path is not None:
            cache[tileset_index0] = Image.open(path).convert("RGBA")
    return cache


def render_background(screen: dict[str, Any]) -> Image.Image:
    sheets = load_tile_sheet_cache()
    background = Image.new("RGBA", DINK_RESOLUTION, (0, 0, 0, 255))

    for screen_tile_index in range(DINK_SCREEN_TILES):
        tile_ref = screen["tile_refs"][screen_tile_index]
        tileset_index0 = tile_ref["tileset_index0"]
        tile_square_index0 = tile_ref["tile_square_index0"]
        sheet = sheets.get(tileset_index0)
        if sheet is None or tile_square_index0 >= DINK_SCREEN_TILES:
            continue

        source_x = (tile_square_index0 % DINK_SCREEN_TILE_COLUMNS) * DINK_SOURCE_TILE_SIZE
        source_y = (tile_square_index0 // DINK_SCREEN_TILE_COLUMNS) * DINK_SOURCE_TILE_SIZE
        tile = sheet.crop((
            source_x,
            source_y,
            source_x + DINK_SOURCE_TILE_SIZE,
            source_y + DINK_SOURCE_TILE_SIZE,
        ))
        dest_x = DINK_PLAY_LEFT + (screen_tile_index % DINK_SCREEN_TILE_COLUMNS) * DINK_SOURCE_TILE_SIZE
        dest_y = DINK_PLAY_TOP + (screen_tile_index // DINK_SCREEN_TILE_COLUMNS) * DINK_SOURCE_TILE_SIZE
        background.alpha_composite(tile, (dest_x, dest_y))

    # Dink editor sprites are emitted below as Solarus custom_entity blocks.
    return background


def emit_tileset(screen_number: int, background: Image.Image) -> str:
    tileset_id = f"dink_map{screen_number:03d}"
    image_path = OUT_TILESET_DIR / f"{tileset_id}.tiles.png"
    data_path = OUT_TILESET_DIR / f"{tileset_id}.dat"

    OUT_TILESET_DIR.mkdir(parents=True, exist_ok=True)
    background.save(image_path)
    data_path.write_text(f"""background_color{{ 0, 0, 0 }}

tile_pattern{{
  id = "background",
  ground = "traversable",
  default_layer = 0,
  x = 0,
  y = 0,
  width = {DINK_RESOLUTION[0]},
  height = {DINK_RESOLUTION[1]},
}}
""", encoding="utf-8")

    return tileset_id


def lua_property(key: str, value: Any) -> str:
    return f'{{ key = "{key}", value = "{value}" }}'


def dink_sprite_properties(sprite: dict[str, Any], state: str) -> list[str]:
    properties = [
        lua_property("dink_sprite_index", sprite["index"]),
        lua_property("dink_seq", sprite["sequence"]),
        lua_property("dink_frame", sprite["frame"]),
        lua_property("dink_type", sprite["type"]),
        lua_property("dink_que", sprite["que"]),
        lua_property("dink_state", state),
    ]
    if sprite["script"]:
        properties.append(lua_property("dink_script", sprite["script"]))
    return properties


def emit_properties(properties: list[str], indent: str = "  ") -> list[str]:
    lines = [indent + "properties = {"]
    for prop in properties:
        lines.append(indent + "  " + prop + ",")
    lines.append(indent + "},")
    return lines


def emit_custom_entity_block(
    *,
    name: str,
    x: int,
    y: int,
    width: int,
    height: int,
    sprite: str,
    enabled_at_start: bool,
    properties: list[str],
    origin_x: int = 8,
    origin_y: int = 13,
) -> list[str]:
    lines = [
        "custom_entity{",
        f'  name = "{name}",',
        "  layer = 0,",
        f"  x = {x},",
        f"  y = {y},",
        f"  width = {width},",
        f"  height = {height},",
        f"  origin_x = {origin_x},",
        f"  origin_y = {origin_y},",
        "  direction = 0,",
        f'  sprite = "{sprite}",',
    ]
    if not enabled_at_start:
        lines.append("  enabled_at_start = false,")
    lines.extend(emit_properties(properties))
    lines.append("}")
    return lines


def emit_wall_block(name: str, wall: dict[str, int]) -> list[str]:
    return [
        "wall{",
        f'  name = "{name}",',
        "  layer = 0,",
        f"  x = {wall['x']},",
        f"  y = {wall['y']},",
        f"  width = {wall['width']},",
        f"  height = {wall['height']},",
        "  stops_hero = true,",
        "  stops_npcs = true,",
        "  stops_enemies = true,",
        "  stops_blocks = true,",
        "  stops_projectiles = true,",
        "}",
    ]


def emit_map_entities(
    screen_number: int,
    screen: dict[str, Any],
    hard_rects: list[dict[str, int]],
    sprite_hard_rects: list[dict[str, int]],
) -> list[str]:
    lines: list[str] = []
    walls = hard_rects + sprite_hard_rects
    prefix = f"screen{screen_number:03d}"

    for wall_index, wall in enumerate(walls, start=1):
        lines.append("")
        lines.extend(emit_wall_block(f"{prefix}_wall_{wall_index:03d}", wall))

    for sprite in screen["sprites"]:
        if sprite["active"] == 0 or sprite["sequence"] == 0:
            continue

        state = "burn" if sprite["sequence"] in BURN_STATE_SEQUENCES else "clean"
        if sprite["script"] == "s1-h1-m":
            lines.append("")
            lines.extend(emit_custom_entity_block(
                name="mother",
                x=sprite["x"],
                y=sprite["y"],
                width=24,
                height=32,
                sprite="npcs/mother",
                enabled_at_start=state == "clean",
                properties=dink_sprite_properties(sprite, state),
            ))
            continue

        name = f"{prefix}_visual_{sprite['index']:03d}"
        if sprite["script"] == "s1-sack":
            name = "pig_feed_sack"

        lines.append("")
        lines.extend(emit_custom_entity_block(
            name=name,
            x=sprite["x"],
            y=sprite["y"],
            width=24 if sprite["script"] == "s1-sack" else 16,
            height=24 if sprite["script"] == "s1-sack" else 16,
            sprite=f"dink_seq/seq{sprite['sequence']:03d}",
            enabled_at_start=state == "clean",
            properties=dink_sprite_properties(sprite, state),
        ))

    return lines


def emit_map_dat(
    screen_number: int,
    tileset_id: str,
    destination: tuple[int, int, int],
    screen: dict[str, Any],
    hard_rects: list[dict[str, int]],
    sprite_hard_rects: list[dict[str, int]],
) -> None:
    map_path = OUT_MAP_DIR / f"{screen_number:03d}.dat"
    OUT_MAP_DIR.mkdir(parents=True, exist_ok=True)
    dest_x, dest_y, dest_direction = destination
    lines = [f"""properties{{
  x = 0,
  y = 0,
  width = {DINK_RESOLUTION[0]},
  height = {DINK_RESOLUTION[1]},
  min_layer = 0,
  max_layer = 0,
  world = "dink_overworld",
  tileset = "{tileset_id}",
  music = "none",
}}

tile{{
  layer = 0,
  x = 0,
  y = 0,
  width = {DINK_RESOLUTION[0]},
  height = {DINK_RESOLUTION[1]},
  pattern = "background",
}}

destination{{
  name = "from_start",
  layer = 0,
  x = {dest_x},
  y = {dest_y},
  direction = {dest_direction},
}}
""".rstrip()]
    lines.extend(emit_map_entities(screen_number, screen, hard_rects, sprite_hard_rects))
    map_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def load_hardness_defaults(path: Path) -> list[int]:
    data = path.read_bytes()
    import struct

    return list(struct.unpack_from(f"<{GFX_TILES_NB_SQUARES}i", data, HARDNESS_DEFAULTS_OFFSET))


def load_sprite_info_overrides() -> dict[tuple[int, int], dict[str, int]]:
    manifest = json.loads(Path("reports/dink_sequences.json").read_text(encoding="utf-8"))
    overrides: dict[tuple[int, int], dict[str, int]] = {}
    for override in manifest["sprite_info_overrides"]:
        overrides[(override["sequence_id"], override["frame"])] = override
    return overrides


def default_origin(width: int, height: int) -> tuple[int, int]:
    x = (width - (width // 2)) + (width // 6)
    y = (height - (height // 4)) - (height // 30)
    return x, y


def find_sequence_frame(sequence: dict[str, Any], frame_number: int) -> dict[str, Any] | None:
    for frame in sequence.get("frames", []):
        if frame["number"] == frame_number:
            return frame
    return None


def get_frame_geometry(
    sequence: dict[str, Any],
    frame_number: int,
    overrides: dict[tuple[int, int], dict[str, int]],
) -> dict[str, Any] | None:
    sequence_id = sequence["sequence_id"]
    frame = find_sequence_frame(sequence, frame_number)
    if frame is None:
        return None

    image = load_virtual_bmp(frame["path"])
    width = image.width
    height = image.height
    override = overrides.get((sequence_id, frame_number))
    sequence_hardbox = sequence.get("hardbox") or {}

    if override is not None:
        origin_x = override["center_x"]
        origin_y = override["center_y"]
        hardbox = {
            "left": override["left"],
            "top": override["top"],
            "right": override["right"],
            "bottom": override["bottom"],
        }
    else:
        if frame_number > 1 and "NOTANIM" in sequence.get("flags", []):
            first_geometry = get_frame_geometry(sequence, 1, overrides)
            if first_geometry is not None:
                origin_x = first_geometry["origin_x"]
                origin_y = first_geometry["origin_y"]
            else:
                origin_x, origin_y = default_origin(width, height)
        elif sequence_hardbox.get("center_x", 0) > 0 and sequence_hardbox.get("center_y", 0) > 0:
            origin_x = sequence_hardbox["center_x"]
            origin_y = sequence_hardbox["center_y"]
        else:
            origin_x, origin_y = default_origin(width, height)

        if sequence_hardbox.get("right", 0) > 0 and sequence_hardbox.get("bottom", 0) > 0:
            hardbox = {
                "left": sequence_hardbox["left"],
                "top": sequence_hardbox["top"],
                "right": sequence_hardbox["right"],
                "bottom": sequence_hardbox["bottom"],
            }
        else:
            hardbox = {
                "left": -(width // 4),
                "top": -(height // 10),
                "right": width // 4,
                "bottom": height // 10,
            }

    return {
        "width": width,
        "height": height,
        "origin_x": origin_x,
        "origin_y": origin_y,
        "hardbox": hardbox,
    }


def clip_dink_play_rect(rect: dict[str, int]) -> dict[str, int] | None:
    left = max(20, rect["x"])
    top = max(0, rect["y"])
    right = min(620, rect["x"] + rect["width"])
    bottom = min(400, rect["y"] + rect["height"])

    if right <= left or bottom <= top:
        return None

    return {
        "x": left,
        "y": top,
        "width": right - left,
        "height": bottom - top,
    }


def shrink_for_solarus_hero(rect: dict[str, int]) -> dict[str, int] | None:
    if rect.get("seq") == 31:
        return rect

    shrink_x = min(16, max(0, (rect["width"] - 16) // 2))
    shrink_y = min(4, max(0, (rect["height"] - 8) // 2))
    if shrink_x <= 0 and shrink_y <= 0:
        return rect

    shrunk = dict(rect)
    shrunk["x"] += shrink_x
    shrunk["y"] += shrink_y
    shrunk["width"] -= shrink_x * 2
    shrunk["height"] -= shrink_y * 2

    if shrunk["width"] <= 0 or shrunk["height"] <= 0:
        return None

    return shrunk


def quantize_solarus_wall(rect: dict[str, int]) -> dict[str, int] | None:
    width = (rect["width"] // 8) * 8
    height = (rect["height"] // 8) * 8

    if width <= 0 or height <= 0:
        return None

    quantized = dict(rect)
    quantized["width"] = width
    quantized["height"] = height
    return quantized


def make_sprite_hardness_rects(screen: dict[str, Any]) -> list[dict[str, int]]:
    sequences = load_full_sequence_lookup()
    overrides = load_sprite_info_overrides()
    rects: list[dict[str, int]] = []

    for sprite in screen["sprites"]:
        if sprite["active"] == 0 or sprite["sequence"] == 0 or sprite["hard"] != 0:
            continue

        sequence = sequences.get(sprite["sequence"])
        if sequence is None:
            continue

        geometry = get_frame_geometry(sequence, sprite["frame"], overrides)
        if geometry is None:
            continue

        hardbox = geometry["hardbox"]
        rect = {
            "x": sprite["x"] + hardbox["left"],
            "y": sprite["y"] + hardbox["top"],
            "width": hardbox["right"] - hardbox["left"],
            "height": hardbox["bottom"] - hardbox["top"],
            "sprite_index": sprite["index"],
            "seq": sprite["sequence"],
            "frame": sprite["frame"],
        }
        clipped = clip_dink_play_rect(rect)
        if clipped is None:
            continue

        clipped["sprite_index"] = rect["sprite_index"]
        clipped["seq"] = rect["seq"]
        clipped["frame"] = rect["frame"]
        shrunk = shrink_for_solarus_hero(clipped)
        if shrunk is None:
            continue

        quantized = quantize_solarus_wall(shrunk)
        if quantized is not None:
            rects.append(quantized)

    return rects


def make_hardness_rects(screen: dict[str, Any], hard_path: Path) -> list[dict[str, int]]:
    hard_data = hard_path.read_bytes()
    defaults = load_hardness_defaults(hard_path)
    rects: list[dict[str, int]] = []

    for screen_tile_index in range(DINK_SCREEN_TILES):
        tile_ref = screen["tile_refs"][screen_tile_index]
        full_index = tile_ref["square_full_idx0"]
        hard_index = tile_ref["althard"] if tile_ref["althard"] > 0 else defaults[full_index]
        mask = get_hardness_mask(hard_data, hard_index)
        blocked = [
            (offset % HARDNESS_MASK_SIZE, offset // HARDNESS_MASK_SIZE)
            for offset, value in enumerate(mask)
            if value and offset % HARDNESS_MASK_SIZE < DINK_SOURCE_TILE_SIZE and offset // HARDNESS_MASK_SIZE < DINK_SOURCE_TILE_SIZE
        ]
        if not blocked:
            continue

        min_x = min(x for x, _ in blocked)
        min_y = min(y for _, y in blocked)
        max_x = max(x for x, _ in blocked) + 1
        max_y = max(y for _, y in blocked) + 1
        if max_x - min_x < 4 or max_y - min_y < 4:
            continue

        tile_x = DINK_PLAY_LEFT + (screen_tile_index % DINK_SCREEN_TILE_COLUMNS) * DINK_SOURCE_TILE_SIZE
        tile_y = DINK_PLAY_TOP + (screen_tile_index // DINK_SCREEN_TILE_COLUMNS) * DINK_SOURCE_TILE_SIZE
        rect = {
            "x": tile_x + min_x,
            "y": tile_y + min_y,
            "width": max_x - min_x,
            "height": max_y - min_y,
        }
        quantized = quantize_solarus_wall(rect)
        if quantized is not None:
            rects.append(quantized)

    return rects


def lua_string(value: str) -> str:
    return json.dumps(value)


def emit_lua_table(name: str, rows: list[dict[str, Any]]) -> list[str]:
    lines = [f"local {name} = {{"]
    for row in rows:
        fields = []
        for key, value in row.items():
            if isinstance(value, str):
                fields.append(f"{key} = {lua_string(value)}")
            else:
                fields.append(f"{key} = {value}")
        lines.append("  { " + ", ".join(fields) + " },")
    lines.append("}")
    return lines


def emit_porting_report_lua(
    screen_number: int,
    screen: dict[str, Any],
    hard_rects: list[dict[str, int]],
    sprite_hard_rects: list[dict[str, int]],
) -> None:
    OUT_REPORT_DIR.mkdir(parents=True, exist_ok=True)
    path = OUT_REPORT_DIR / f"dink_screen{screen_number:03d}_entities.lua"

    clean_visuals = []
    burn_visuals = []
    for sprite in screen["sprites"]:
        if sprite["active"] == 0 or sprite["sequence"] == 0:
            continue
        if sprite["script"] in SCRIPT_HANDLED_VISUALS:
            continue
        entry = {
            "sprite_index": sprite["index"],
            "x": sprite["x"],
            "y": sprite["y"],
            "seq": sprite["sequence"],
            "frame": sprite["frame"],
            "type": sprite["type"],
            "que": sprite["que"],
        }
        if sprite["script"]:
            entry["script"] = sprite["script"]
        if sprite["sequence"] in BURN_STATE_SEQUENCES:
            burn_visuals.append(entry)
        else:
            clean_visuals.append(entry)

    lines = [
        "-- Generated by tools/convert_dink_map.py from Dink reference map data.",
        "-- Porting report only; runtime placement belongs in the Solarus map .dat.",
        "",
    ]
    lines.extend(emit_lua_table("clean_visuals", clean_visuals))
    lines.append("")
    lines.extend(emit_lua_table("burn_visuals", burn_visuals))
    lines.append("")
    lines.extend(emit_lua_table("hard_walls", hard_rects))
    lines.append("")
    lines.extend(emit_lua_table("sprite_walls", sprite_hard_rects))
    lines.append("")
    lines.append("return {")
    lines.append("  clean_visuals = clean_visuals,")
    lines.append("  burn_visuals = burn_visuals,")
    lines.append("  hard_walls = hard_walls,")
    lines.append("  sprite_walls = sprite_walls,")
    lines.append("}")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def ensure_project_db_tileset(screen_number: int, tileset_id: str) -> None:
    if not PROJECT_DB.exists():
        return

    content = PROJECT_DB.read_text(encoding="utf-8")
    needle = f'id = "{tileset_id}"'
    if needle in content:
        return

    insert_after = 'tileset{  id = "dink_ts01",     description = "Dink Ts01 converted tileset" }\n'
    line = f'tileset{{  id = "{tileset_id}",   description = "Generated Dink screen {screen_number:03d} background" }}\n'
    if insert_after in content:
        content = content.replace(insert_after, insert_after + line)
    else:
        content = line + content
    PROJECT_DB.write_text(content, encoding="utf-8")


def convert_screen(screen_number: int) -> None:
    sequences = load_sequence_lookup()
    map_data = (DINK_ROOT / "Map.dat").read_bytes()
    start = (screen_number - 1) * MAP_SCREEN_SIZE
    screen = parse_screen(map_data[start:start + MAP_SCREEN_SIZE], screen_number, sequences)

    background = render_background(screen)
    tileset_id = emit_tileset(screen_number, background)
    hard_rects = make_hardness_rects(screen, DINK_ROOT / "Hard.dat")
    sprite_hard_rects = make_sprite_hardness_rects(screen)
    emit_porting_report_lua(screen_number, screen, hard_rects, sprite_hard_rects)
    emit_map_dat(screen_number, tileset_id, destination=(334, 161, 2), screen=screen, hard_rects=hard_rects, sprite_hard_rects=sprite_hard_rects)
    ensure_project_db_tileset(screen_number, tileset_id)

    print(f"Converted screen {screen_number:03d}")
    print(f"Tileset: {tileset_id}")
    print(f"Visible tile refs: {TILE_REFS_PER_SCREEN - 1}")
    print(f"Generated hardness rectangles: {len(hard_rects)}")
    print(f"Generated sprite hardness rectangles: {len(sprite_hard_rects)}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("screen", nargs="?", type=int, default=1)
    args = parser.parse_args()
    convert_screen(args.screen)


if __name__ == "__main__":
    main()
