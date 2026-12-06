"""Thin CLI; core modules can be used by a future desktop front end."""
import argparse
import json
import subprocess
import sys
import wave
from pathlib import Path
from . import audio, project
from .build import build, verify, export


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="mg-bank")
    p.add_argument("--project", type=Path, default=Path("library"), help="Library workspace (default: library)")
    sub = p.add_subparsers(dest="command", required=True)
    q = sub.add_parser("init", help="Create a library")
    q.add_argument("--name", default="Performance library")
    q = sub.add_parser("reserve", help="Reserve addresses occupied on an existing card (read-only scan)")
    q.add_argument("card", type=Path)
    q = sub.add_parser("add", help="Import original audio files or directories")
    q.add_argument("paths", nargs="+", type=Path)
    q.add_argument("--bank", required=True, type=str.upper)
    q.add_argument("--bits", type=int, choices=[8, 16], default=16)
    sub.add_parser("list", help="List assigned samples")
    q = sub.add_parser("edit", help="Edit sample metadata without changing address")
    q.add_argument("address", type=str.upper)
    q.add_argument("--title")
    q.add_argument("--tag", action="append", help="Repeat to set multiple tags")
    q.add_argument("--notes")
    q.add_argument("--bits", type=int, choices=[8, 16])
    q = sub.add_parser("audition", help="Play imported source, or converted build sample")
    q.add_argument("address", type=str.upper)
    q.add_argument("--build", type=Path)
    q = sub.add_parser("build", help="Convert and validate into a new build directory")
    q.add_argument("output", type=Path)
    q = sub.add_parser("verify", help="Validate all WAV files and checksums")
    q.add_argument("output", type=Path)
    q = sub.add_parser("export", help="Plan additive copy; --apply actually writes")
    q.add_argument("output", type=Path)
    q.add_argument("destination", type=Path)
    q.add_argument("--apply", action="store_true")
    return p


def main(argv=None) -> int:
    a = parser().parse_args(argv)
    try:
        root = a.project
        if a.command == "init":
            project.init(root, a.name)
            print(f"Created {root}")
        elif a.command == "reserve":
            print("Reserved:", ", ".join(project.reserve(root, a.card)) or "none")
        elif a.command == "add":
            entries = project.add(root, a.paths, a.bank, a.bits)
            for s in entries:
                print(f"{s['address']}  {s['title']}")
            print(f"Imported {len(entries)} new sample(s)")
        elif a.command == "list":
            data = project.load(root)
            for s in data["samples"]:
                print(f"{s['address']}  {s['title']}  [{s['bits']}-bit]  {', '.join(s['tags'])}")
            print(f"{len(data['samples'])} assigned; {len(data['reserved'])} reserved")
        elif a.command == "edit":
            print(json.dumps(project.edit(root, a.address, a.title, a.tag, a.notes, a.bits), indent=2))
        elif a.command == "audition":
            if a.build:
                data = verify(a.build)
                s = project.get_sample(data, a.address)
                audio.audition(a.build / "sd_root" / s["filename"])
            else:
                s = project.get_sample(project.load(root), a.address)
                audio.audition(project.source_path(root, s))
        elif a.command == "build":
            data = build(root, a.output)
            print(f"Built and verified {len(data['samples'])} samples in {a.output / 'sd_root'}")
        elif a.command == "verify":
            print(f"Verified {len(verify(a.output)['samples'])} samples")
        elif a.command == "export":
            plan = export(a.output, a.destination, a.apply)
            print(json.dumps(plan, indent=2))
            if plan["conflicts"]:
                print("Conflicts: nothing written", file=sys.stderr)
                return 2
            print("Export complete" if a.apply else "Dry run: nothing written; add --apply to copy")
        return 0
    except (ValueError, OSError, KeyError, wave.Error, EOFError, subprocess.CalledProcessError) as e:
        print(f"Error: {e}", file=sys.stderr)
        if isinstance(e, subprocess.CalledProcessError) and e.stderr:
            print(e.stderr, file=sys.stderr)
        return 1
