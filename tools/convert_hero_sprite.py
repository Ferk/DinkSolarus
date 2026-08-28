#!/usr/bin/env python3
"""Build a first Solarus hero sprite from Dink's base walk/idle frames."""

from __future__ import annotations

import io
import json
import struct
from pathlib import Path
from typing import Any

from PIL import Image


DINK_ROOT = Path("reference/freedink-data/dink")
MANIFEST = Path("reports/dink_sequences.json")
SPRITE_DIR = Path("data/sprites/hero")


SOLARUS_DIRECTIONS = [
    {"solarus": 0, "dink": 6, "walk_seq": 76, "idle_seq": 16},
    {"solarus": 1, "dink": 8, "walk_seq": 78, "idle_seq": 18},
    {"solarus": 2, "dink": 4, "walk_seq": 74, "idle_seq": 14},
    {"solarus": 3, "dink": 2, "walk_seq": 72, "idle_seq": 12},
]

SOLARUS_8_DIRECTIONS = [
    {"solarus": 0, "dink": 6, "walk_seq": 76, "idle_seq": 16},
    {"solarus": 1, "dink": 9, "walk_seq": 79, "idle_seq": 16},
    {"solarus": 2, "dink": 8, "walk_seq": 78, "idle_seq": 18},
    {"solarus": 3, "dink": 7, "walk_seq": 77, "idle_seq": 18},
    {"solarus": 4, "dink": 4, "walk_seq": 74, "idle_seq": 14},
    {"solarus": 5, "dink": 1, "walk_seq": 71, "idle_seq": 14},
    {"solarus": 6, "dink": 2, "walk_seq": 72, "idle_seq": 12},
    {"solarus": 7, "dink": 3, "walk_seq": 73, "idle_seq": 12},
]


def parse_dir_ff(path: Path) -> dict[str, bytes]:
    data = path.read_bytes()
    if len(data) < 4:
        raise ValueError(f"{path} is too short to be a dir.ff archive")

    count = struct.unpack_from("<I", data, 0)[0]
    cursor = 4
    entries: list[tuple[int, str]] = []

    for _ in range(count):
        offset = struct.unpack_from("<I", data, cursor)[0]
        cursor += 4
        end = data.index(b"\0", cursor)
        name = data[cursor:end].decode("ascii")
        cursor = end + 1
        if len(entries) + 1 < count:
            for padding in range(4):
                next_entry = cursor + padding
                name_start = next_entry + 4
                if name_start >= len(data):
                    continue
                candidate = struct.unpack_from("<I", data, next_entry)[0]
                if not offset < candidate < len(data):
                    continue
                try:
                    next_end = data.index(b"\0", name_start)
                except ValueError:
                    continue
                next_name = data[name_start:next_end]
                if next_name and all(32 <= byte < 127 for byte in next_name):
                    cursor = next_entry
                    break
        entries.append((offset, name))

    files: dict[str, bytes] = {}
    for index, (offset, name) in enumerate(entries):
        next_offset = entries[index + 1][0] if index + 1 < len(entries) else len(data)
        files[name.lower()] = data[offset:next_offset]

    return files


def load_sequence_lookup() -> dict[int, dict[str, Any]]:
    data = json.loads(MANIFEST.read_text(encoding="utf-8"))
    lookup: dict[int, dict[str, Any]] = {}
    for load in data["sequence_loads"]:
        sequence_id = load["sequence_id"]
        if sequence_id not in lookup:
            lookup[sequence_id] = load
    return lookup


def load_virtual_bmp(path_ref: str) -> Image.Image:
    if not path_ref.endswith("#dir.ff"):
        return Image.open(DINK_ROOT / path_ref).convert("RGBA")

    virtual_path = Path(path_ref.removesuffix("#dir.ff"))
    archive_path = DINK_ROOT / virtual_path.parent / "dir.ff"
    files = parse_dir_ff(archive_path)
    bmp_data = files[virtual_path.name.lower()]
    image = Image.open(io.BytesIO(bmp_data)).convert("RGBA")

    transparent = image.getpixel((0, 0))
    pixels = image.load()
    for y in range(image.height):
        for x in range(image.width):
            if pixels[x, y] == transparent:
                pixels[x, y] = (transparent[0], transparent[1], transparent[2], 0)

    return image


def frames_for_sequence(sequence: dict[str, Any], stopped: bool = False) -> list[Image.Image]:
    frames = [load_virtual_bmp(frame["path"]) for frame in sequence["frames"]]
    if stopped and len(frames) >= 4:
        return [frames[0], frames[1], frames[2], frames[3], frames[2], frames[1]]
    return frames


def build_sheet(sprite_name: str, animation: str, sequences: list[dict[str, Any]], stopped: bool) -> tuple[Image.Image, list[dict[str, int]]]:
    rows: list[dict[str, Any]] = []
    width = 0
    height = 0

    for sequence in sequences:
        frames = frames_for_sequence(sequence, stopped=stopped)
        frame_width = max(frame.width for frame in frames)
        frame_height = max(frame.height for frame in frames)
        row_width = frame_width * len(frames)
        rows.append({
            "sequence": sequence,
            "frames": frames,
            "frame_width": frame_width,
            "frame_height": frame_height,
            "x": 0,
            "y": height,
        })
        width = max(width, row_width)
        height += frame_height

    sheet = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    directions: list[dict[str, int]] = []

    for row in rows:
        sequence = row["sequence"]
        hardbox = sequence["hardbox"] or {}
        for index, frame in enumerate(row["frames"]):
            sheet.alpha_composite(frame, (index * row["frame_width"], row["y"]))

        directions.append({
            "x": row["x"],
            "y": row["y"],
            "frame_width": row["frame_width"],
            "frame_height": row["frame_height"],
            "origin_x": int(hardbox.get("center_x", row["frame_width"] // 2)),
            "origin_y": int(hardbox.get("center_y", row["frame_height"] - 8)),
            "num_frames": len(row["frames"]),
        })

    SPRITE_DIR.mkdir(parents=True, exist_ok=True)
    sheet.save(SPRITE_DIR / f"{sprite_name}_{animation}.png")
    return sheet, directions


def emit_sprite_dat(sprite_name: str, stopped: list[dict[str, int]], walking: list[dict[str, int]]) -> None:
    def direction_block(direction: dict[str, int], comma: str = ",") -> str:
        return f"""    {{
      x = {direction["x"]},
      y = {direction["y"]},
      frame_width = {direction["frame_width"]},
      frame_height = {direction["frame_height"]},
      origin_x = {direction["origin_x"]},
      origin_y = {direction["origin_y"]},
      num_frames = {direction["num_frames"]},
    }}{comma}"""

    stopped_blocks = "\n".join(direction_block(direction) for direction in stopped)
    walking_blocks = "\n".join(direction_block(direction) for direction in walking)

    (SPRITE_DIR / f"{sprite_name}.dat").write_text(f"""animation {{
  name = "stopped",
  src_image = "hero/{sprite_name}_stopped.png",
  frame_delay = 250,
  frame_to_loop_on = 0,
  directions = {{
{stopped_blocks}
  }}
}}

animation {{
  name = "walking",
  src_image = "hero/{sprite_name}_walking.png",
  frame_delay = 75,
  frame_to_loop_on = 0,
  directions = {{
{walking_blocks}
  }}
}}
""", encoding="utf-8")


def emit_named_direction_sprite_dat(sprite_name: str, stopped: list[dict[str, int]], walking: list[dict[str, int]]) -> None:
    def animation_block(animation: str, direction_index: int, direction: dict[str, int]) -> str:
        return f"""animation {{
  name = "{animation}_{direction_index}",
  src_image = "hero/{sprite_name}_{animation}.png",
  frame_delay = {250 if animation == "stopped" else 75},
  frame_to_loop_on = 0,
  directions = {{
    {{
      x = {direction["x"]},
      y = {direction["y"]},
      frame_width = {direction["frame_width"]},
      frame_height = {direction["frame_height"]},
      origin_x = {direction["origin_x"]},
      origin_y = {direction["origin_y"]},
      num_frames = {direction["num_frames"]},
    }},
  }}
}}"""

    blocks = []
    for index, direction in enumerate(stopped):
      blocks.append(animation_block("stopped", index, direction))
    for index, direction in enumerate(walking):
      blocks.append(animation_block("walking", index, direction))

    (SPRITE_DIR / f"{sprite_name}.dat").write_text("\n\n".join(blocks) + "\n", encoding="utf-8")


def emit_transparent_tunic() -> None:
    Image.new("RGBA", (8, 32), (0, 0, 0, 0)).save(SPRITE_DIR / "transparent_tunic.png")
    blocks = []
    for animation in ["stopped", "walking"]:
        directions = "\n".join(
            "    { x = 0, y = 0, frame_width = 8, frame_height = 8, origin_x = 4, origin_y = 4 },"
            for _ in range(4)
        )
        blocks.append(f"""animation {{
  name = "{animation}",
  src_image = "hero/transparent_tunic.png",
  directions = {{
{directions}
  }}
}}""")

    (SPRITE_DIR / "transparent_tunic.dat").write_text("\n\n".join(blocks) + "\n", encoding="utf-8")


def main() -> None:
    lookup = load_sequence_lookup()
    stopped_sequences = [lookup[item["idle_seq"]] for item in SOLARUS_DIRECTIONS]
    walking_sequences = [lookup[item["walk_seq"]] for item in SOLARUS_DIRECTIONS]
    stopped8_sequences = [lookup[item["idle_seq"]] for item in SOLARUS_8_DIRECTIONS]
    walking8_sequences = [lookup[item["walk_seq"]] for item in SOLARUS_8_DIRECTIONS]

    _, stopped = build_sheet("tunic1", "stopped", stopped_sequences, stopped=True)
    _, walking = build_sheet("tunic1", "walking", walking_sequences, stopped=False)
    emit_sprite_dat("tunic1", stopped, walking)

    _, stopped8 = build_sheet("dink8", "stopped", stopped8_sequences, stopped=True)
    _, walking8 = build_sheet("dink8", "walking", walking8_sequences, stopped=False)
    emit_named_direction_sprite_dat("dink8", stopped8, walking8)
    emit_transparent_tunic()

    print("Wrote data/sprites/hero/tunic1.dat")
    print("Wrote data/sprites/hero/tunic1_stopped.png")
    print("Wrote data/sprites/hero/tunic1_walking.png")
    print("Wrote data/sprites/hero/dink8.dat")
    print("Wrote data/sprites/hero/dink8_stopped.png")
    print("Wrote data/sprites/hero/dink8_walking.png")
    print("Wrote data/sprites/hero/transparent_tunic.dat")


if __name__ == "__main__":
    main()
