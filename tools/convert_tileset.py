#!/usr/bin/env python3
"""Convert the first Dink tilesheet into a Solarus tileset resource."""

from __future__ import annotations

from pathlib import Path

from PIL import Image


SOURCE = Path("reference/freedink-data/dink/Tiles/Ts01.bmp")
TILESET_IMAGE = Path("data/tilesets/dink_ts01.tiles.png")
TILESET_DATA = Path("data/tilesets/dink_ts01.dat")
SOURCE_TILE_SIZE = 50
OUTPUT_TILE_SIZE = 48


def main() -> None:
    source = Image.open(SOURCE).convert("RGBA")
    TILESET_IMAGE.parent.mkdir(parents=True, exist_ok=True)

    columns = source.width // SOURCE_TILE_SIZE
    rows = source.height // SOURCE_TILE_SIZE
    output = Image.new("RGBA", (columns * OUTPUT_TILE_SIZE, rows * OUTPUT_TILE_SIZE), (0, 0, 0, 0))

    for row in range(rows):
        for column in range(columns):
            tile = source.crop((
                column * SOURCE_TILE_SIZE,
                row * SOURCE_TILE_SIZE,
                (column + 1) * SOURCE_TILE_SIZE,
                (row + 1) * SOURCE_TILE_SIZE,
            ))
            tile = tile.resize((OUTPUT_TILE_SIZE, OUTPUT_TILE_SIZE), Image.Resampling.LANCZOS)
            output.alpha_composite(tile, (column * OUTPUT_TILE_SIZE, row * OUTPUT_TILE_SIZE))

    output.save(TILESET_IMAGE)
    blocks = ["background_color{ 34, 92, 44 }", ""]

    for row in range(rows):
        for column in range(columns):
            pattern_id = f"ts01_{row:02d}_{column:02d}"
            blocks.append(f"""tile_pattern{{
  id = "{pattern_id}",
  ground = "traversable",
  default_layer = 0,
  x = {column * OUTPUT_TILE_SIZE},
  y = {row * OUTPUT_TILE_SIZE},
  width = {OUTPUT_TILE_SIZE},
  height = {OUTPUT_TILE_SIZE},
}}""")

    TILESET_DATA.write_text("\n\n".join(blocks) + "\n", encoding="utf-8")
    print(f"Wrote {TILESET_IMAGE}")
    print(f"Wrote {TILESET_DATA}")
    print(f"Patterns: {columns * rows}")


if __name__ == "__main__":
    main()
