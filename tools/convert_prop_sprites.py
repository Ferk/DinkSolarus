#!/usr/bin/env python3
"""Convert first static Dink prop sequences used by hand-ported scripts."""

from __future__ import annotations

import json
from math import floor
from pathlib import Path

from PIL import Image

from convert_hero_sprite import load_sequence_lookup, load_virtual_bmp


MANIFEST = Path("reports/dink_sequences.json")
SPRITE_ROOT = Path("data/sprites")


def load_sprite_info(sequence_id: int) -> dict[int, dict[str, int]]:
    data = json.loads(MANIFEST.read_text(encoding="utf-8"))
    info = {}
    for override in data["sprite_info_overrides"]:
        if override["sequence_id"] == sequence_id:
            info[override["frame"]] = override
    return info


def default_origin(width: int, height: int) -> tuple[int, int]:
    x = (width - (width // 2)) + (width // 6)
    y = (height - (height // 4)) - (height // 30)
    return x, y


def get_origin(sequence: dict, overrides: dict[int, dict[str, int]], frame_number: int, frame_width: int, frame_height: int) -> tuple[int, int]:
    override = overrides.get(frame_number)
    if override is not None:
        return override["center_x"], override["center_y"]

    hardbox = sequence.get("hardbox") or {}
    if hardbox.get("center_x", 0) > 0 and hardbox.get("center_y", 0) > 0:
        return hardbox["center_x"], hardbox["center_y"]

    if frame_number > 1 and "NOTANIM" in sequence.get("flags", []):
        first_override = overrides.get(1)
        if first_override is not None:
            return first_override["center_x"], first_override["center_y"]

    return default_origin(frame_width, frame_height)


def convert_static_sequence(sequence_id: int, sprite_id: str) -> None:
    lookup = load_sequence_lookup()
    sequence = lookup[sequence_id]
    overrides = load_sprite_info(sequence_id)
    frames = [(frame["number"], load_virtual_bmp(frame["path"])) for frame in sequence["frames"]]
    sprite_png = SPRITE_ROOT / f"{sprite_id}.png"
    sprite_dat = SPRITE_ROOT / f"{sprite_id}.dat"

    frame_width = max(frame.width for _, frame in frames)
    frame_height = max(frame.height for _, frame in frames)
    columns = max(1, min(len(frames), floor(2048 / frame_width)))
    rows = (len(frames) + columns - 1) // columns
    sheet = Image.new("RGBA", (frame_width * columns, frame_height * rows), (0, 0, 0, 0))
    blocks = []

    for index, (frame_number, frame) in enumerate(frames):
        x = (index % columns) * frame_width
        y = (index // columns) * frame_height
        sheet.alpha_composite(frame, (x, y))
        origin_x, origin_y = get_origin(sequence, overrides, frame_number, frame.width, frame.height)
        blocks.append(f"""animation {{
  name = "frame_{frame_number}",
  src_image = "{sprite_id}.png",
  directions = {{
    {{
      x = {x},
      y = {y},
      frame_width = {frame_width},
      frame_height = {frame_height},
      origin_x = {origin_x},
      origin_y = {origin_y},
    }},
  }},
}}""")

    sprite_png.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(sprite_png)
    sprite_dat.write_text("\n\n".join(blocks) + "\n", encoding="utf-8")
    print(f"Wrote {sprite_png}")
    print(f"Wrote {sprite_dat}")


def main() -> None:
    convert_static_sequence(95, "props/rock")
    convert_static_sequence(353, "npcs/mother")
    convert_static_sequence(438, "items/pig_feed_icon")
    convert_static_sequence(463, "props/pig_feed_sack")
    for sequence_id in [31, 64, 70, 86, 87, 155, 156, 157, 158, 161, 165, 355, 421, 422, 427]:
        convert_static_sequence(sequence_id, f"dink_seq/seq{sequence_id:03d}")


if __name__ == "__main__":
    main()
