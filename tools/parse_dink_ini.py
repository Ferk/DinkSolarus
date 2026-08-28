#!/usr/bin/env python3
"""Parse Dink.ini into a porting manifest for Solarus conversion work."""

from __future__ import annotations

import argparse
import json
import re
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any


COMMENT_RE = re.compile(r"(?://|;).*$")
FRAME_RE = re.compile(r"^(?P<prefix>.*?)(?P<number>\d+)\.bmp$", re.IGNORECASE)
DIRFF_NAME_RE = re.compile(rb"[A-Za-z0-9_#-]+\.BMP", re.IGNORECASE)


def strip_comment(line: str) -> str:
    return COMMENT_RE.sub("", line).strip()


def normalize_dink_path(path: str) -> str:
    return path.replace("\\", "/").strip().lower()


def parse_int(value: str) -> int | None:
    try:
        return int(value)
    except ValueError:
        return None


def build_file_index(root: Path) -> dict[str, str]:
    index: dict[str, str] = {}
    for path in root.rglob("*"):
        if path.is_file():
            relative = path.relative_to(root).as_posix()
            index[relative.lower()] = relative

            if path.name.lower() == "dir.ff":
                parent = path.parent.relative_to(root).as_posix()
                for match in DIRFF_NAME_RE.finditer(path.read_bytes()):
                    name = match.group(0).decode("ascii", errors="ignore")
                    virtual_path = f"{parent}/{name}"
                    index[virtual_path.lower()] = f"{virtual_path}#dir.ff"

    return index


def find_frames(prefix: str, file_index: dict[str, str]) -> list[dict[str, Any]]:
    normalized_prefix = normalize_dink_path(prefix)
    frames = []

    for lowered_path, original_path in file_index.items():
        match = FRAME_RE.match(lowered_path)
        if match is None:
            continue
        if match.group("prefix") != normalized_prefix:
            continue
        frames.append({
            "number": int(match.group("number")),
            "path": original_path,
        })

    return sorted(frames, key=lambda frame: frame["number"])


def parse_load_sequence(command: str, tokens: list[str], line_no: int, raw: str) -> dict[str, Any]:
    if len(tokens) < 3:
        return {
            "command": command,
            "line": line_no,
            "raw": raw,
            "error": "expected at least a path and sequence id",
        }

    path = tokens[1]
    sequence_id = parse_int(tokens[2])
    rest = tokens[3:]
    delay = parse_int(rest[0]) if rest else None
    flags = [token for token in rest if parse_int(token) is None]
    numbers = [parse_int(token) for token in rest if parse_int(token) is not None]
    numeric_args = [number for number in numbers if number is not None]

    hardbox = None
    if len(numeric_args) >= 7:
        hardbox = {
            "center_x": numeric_args[1],
            "center_y": numeric_args[2],
            "left": numeric_args[3],
            "top": numeric_args[4],
            "right": numeric_args[5],
            "bottom": numeric_args[6],
        }

    return {
        "command": command,
        "line": line_no,
        "raw": raw,
        "path_prefix": normalize_dink_path(path),
        "sequence_id": sequence_id,
        "delay": delay,
        "flags": flags,
        "numeric_args": numeric_args,
        "hardbox": hardbox,
        "load_now": command == "load_sequence_now",
    }


def parse_ini(path: Path) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    metadata: dict[str, Any] = {}
    events: list[dict[str, Any]] = []

    for line_no, raw_line in enumerate(path.read_text(encoding="latin-1").splitlines(), start=1):
        line = strip_comment(raw_line)
        if not line:
            continue

        tokens = line.split()
        command = tokens[0].lower()

        if command in {"load_sequence", "load_sequence_now"}:
            events.append(parse_load_sequence(command, tokens, line_no, raw_line.rstrip()))
        elif command == "set_frame_frame" and len(tokens) >= 4:
            source_sequence_id = parse_int(tokens[3])
            source_frame = parse_int(tokens[4]) if len(tokens) >= 5 else None
            events.append({
                "command": command,
                "line": line_no,
                "sequence_id": parse_int(tokens[1]),
                "frame": parse_int(tokens[2]),
                "source_sequence_id": source_sequence_id,
                "source_frame": source_frame,
                "terminates_animation": source_sequence_id == -1,
                "raw": raw_line.rstrip(),
            })
        elif command == "set_frame_delay" and len(tokens) >= 4:
            events.append({
                "command": command,
                "line": line_no,
                "sequence_id": parse_int(tokens[1]),
                "frame": parse_int(tokens[2]),
                "delay": parse_int(tokens[3]),
                "raw": raw_line.rstrip(),
            })
        elif command == "set_frame_special" and len(tokens) >= 4:
            events.append({
                "command": command,
                "line": line_no,
                "sequence_id": parse_int(tokens[1]),
                "frame": parse_int(tokens[2]),
                "special": parse_int(tokens[3]),
                "raw": raw_line.rstrip(),
            })
        elif command == "set_sprite_info" and len(tokens) >= 7:
            numbers = [parse_int(token) for token in tokens[1:]]
            events.append({
                "command": command,
                "line": line_no,
                "sequence_id": numbers[0],
                "frame": numbers[1],
                "center_x": numbers[2],
                "center_y": numbers[3],
                "left": numbers[4],
                "top": numbers[5],
                "right": numbers[6],
                "bottom": numbers[7] if len(numbers) >= 8 else None,
                "raw": raw_line.rstrip(),
            })
        elif command.startswith("starting_dink_") and len(tokens) >= 2:
            metadata[command.removeprefix("starting_dink_")] = parse_int(tokens[1]) or tokens[1]
        else:
            events.append({
                "command": command,
                "line": line_no,
                "tokens": tokens[1:],
                "raw": raw_line.rstrip(),
                "unhandled": True,
            })

    return metadata, events


def sequence_category(path_prefix: str) -> str:
    parts = path_prefix.split("/")
    if len(parts) >= 2 and parts[0] == "graphics":
        return parts[1]
    if parts:
        return parts[0]
    return "unknown"


def build_manifest(ini_path: Path, dink_root: Path) -> dict[str, Any]:
    metadata, events = parse_ini(ini_path)
    file_index = build_file_index(dink_root)

    sequence_loads: list[dict[str, Any]] = []
    sequence_ids: defaultdict[int, list[dict[str, Any]]] = defaultdict(list)

    for event in events:
        if event["command"] not in {"load_sequence", "load_sequence_now"}:
            continue

        event = dict(event)
        frames = find_frames(event["path_prefix"], file_index)
        event["frame_count"] = len(frames)
        event["frames"] = frames
        event["missing_frames"] = len(frames) == 0
        event["category"] = sequence_category(event["path_prefix"])
        sequence_loads.append(event)

        sequence_id = event.get("sequence_id")
        if isinstance(sequence_id, int):
            sequence_ids[sequence_id].append(event)

    mutations = [event for event in events if event["command"].startswith("set_frame_")]
    sprite_info = [event for event in events if event["command"] == "set_sprite_info"]
    unhandled = [event for event in events if event.get("unhandled")]
    duplicate_loads = {
        str(sequence_id): loads
        for sequence_id, loads in sorted(sequence_ids.items())
        if len(loads) > 1
    }
    category_counts = Counter(load["category"] for load in sequence_loads)
    command_counts = Counter(event["command"] for event in events)

    return {
        "source": {
            "ini": ini_path.as_posix(),
            "dink_root": dink_root.as_posix(),
        },
        "metadata": metadata,
        "summary": {
            "events": len(events),
            "sequence_loads": len(sequence_loads),
            "unique_sequence_ids": len(sequence_ids),
            "duplicate_sequence_ids": len(duplicate_loads),
            "mutations": len(mutations),
            "sprite_info_overrides": len(sprite_info),
            "unhandled_commands": len(unhandled),
            "missing_frame_sets": sum(1 for load in sequence_loads if load["missing_frames"]),
            "category_counts": dict(sorted(category_counts.items())),
            "command_counts": dict(sorted(command_counts.items())),
        },
        "sequence_loads": sequence_loads,
        "mutations": mutations,
        "sprite_info_overrides": sprite_info,
        "duplicate_loads": duplicate_loads,
        "unhandled": unhandled,
    }


def write_summary(manifest: dict[str, Any], path: Path) -> None:
    summary = manifest["summary"]
    lines = [
        "# Dink.ini Inventory",
        "",
        f"- Sequence loads: {summary['sequence_loads']}",
        f"- Unique sequence ids: {summary['unique_sequence_ids']}",
        f"- Duplicate sequence ids: {summary['duplicate_sequence_ids']}",
        f"- Frame mutations: {summary['mutations']}",
        f"- Sprite info overrides: {summary['sprite_info_overrides']}",
        f"- Missing frame sets: {summary['missing_frame_sets']}",
        f"- Unhandled commands: {summary['unhandled_commands']}",
        "",
        "## Categories",
        "",
    ]

    for category, count in summary["category_counts"].items():
        lines.append(f"- `{category}`: {count}")

    lines.extend(["", "## Duplicate Sequence Ids", ""])
    duplicate_loads = manifest["duplicate_loads"]
    if duplicate_loads:
        for sequence_id, loads in duplicate_loads.items():
            paths = ", ".join(load["path_prefix"] for load in loads)
            lines.append(f"- `{sequence_id}`: {paths}")
    else:
        lines.append("- None")

    lines.extend(["", "## Missing Frame Sets", ""])
    missing = [load for load in manifest["sequence_loads"] if load["missing_frames"]]
    if missing:
        for load in missing:
            lines.append(f"- line {load['line']}: seq `{load['sequence_id']}` `{load['path_prefix']}`")
    else:
        lines.append("- None")

    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ini", default="reference/freedink-data/dink/Dink.ini", type=Path)
    parser.add_argument("--dink-root", default="reference/freedink-data/dink", type=Path)
    parser.add_argument("--out", default="reports/dink_sequences.json", type=Path)
    parser.add_argument("--summary", default="reports/dink_sequences.md", type=Path)
    args = parser.parse_args()

    manifest = build_manifest(args.ini, args.dink_root)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    write_summary(manifest, args.summary)

    summary = manifest["summary"]
    print(f"Wrote {args.out} and {args.summary}")
    print(f"Loaded {summary['sequence_loads']} sequence declarations across {summary['unique_sequence_ids']} ids")
    print(f"Missing frame sets: {summary['missing_frame_sets']}")


if __name__ == "__main__":
    main()
