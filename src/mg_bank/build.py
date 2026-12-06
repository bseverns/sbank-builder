"""Transactional local build and additive, opt-in export."""
import csv
import json
import shutil
import tempfile
from pathlib import Path
from .audio import convert, inspect_wav, sha256
from .device import check_address
from .project import load, source_path


def build(root: Path, target: Path) -> dict:
    data = load(root)
    if not data["samples"]:
        raise ValueError("No samples in library")
    if target.exists() or target.is_symlink():
        raise ValueError(f"Build destination already exists: {target}")
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=target.parent, prefix=".mg-build-") as temp:
        stage = Path(temp) / "build"
        card = stage / "sd_root"
        card.mkdir(parents=True)
        results = []
        for sample in data["samples"]:
            source = source_path(root, sample)
            if sha256(source) != sample["sha256"]:
                raise ValueError(f"Source changed: {sample['address']}")
            filename = sample["address"] + ".WAV"
            output = card / filename
            props = convert(source, output, sample["bits"])
            results.append({**sample, **props, "filename": filename,
                            "output_sha256": sha256(output), "bytes": output.stat().st_size})
        manifest = {"schema": 1, "library": data["name"], "banks": data["banks"], "samples": results}
        (stage / "manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        with (stage / "bank-map.csv").open("w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["address", "category", "title", "seconds", "bits", "tags", "notes", "original_name"])
            for s in results:
                writer.writerow([s["address"], data["banks"].get(s["address"][0], ""), s["title"], s["seconds"], s["bits"], "; ".join(s["tags"]), s["notes"], s["original_name"]])
        lines = [data["name"], "=" * len(data["name"]), "Imported sample addresses (not hardware presets)", ""]
        for s in results:
            lines.append(f"{s['address']}  {s['title']}  ({s['seconds']:.1f}s)" + (f" — {s['notes']}" if s["notes"] else ""))
        (stage / "bank-map.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
        verify(stage)
        stage.rename(target)
    return manifest


def verify(target: Path) -> dict:
    data = json.loads((target / "manifest.json").read_text(encoding="utf-8"))
    if data.get("schema") != 1 or not data["samples"]:
        raise ValueError("Invalid or empty build manifest")
    expected = set()
    for s in data["samples"]:
        filename = check_address(s["address"]) + ".WAV"
        if filename != s["filename"] or filename in expected:
            raise ValueError("Invalid or duplicate build address")
        expected.add(filename)
        path = target / "sd_root" / filename
        if not path.is_file() or path.is_symlink():
            raise ValueError(f"Missing or linked sample: {filename}")
        props = inspect_wav(path, s["bits"])
        if props["frames"] != s["frames"] or sha256(path) != s["output_sha256"]:
            raise ValueError(f"Build content mismatch: {filename}")
    if {p.name for p in (target / "sd_root").iterdir()} != expected:
        raise ValueError("Unexpected files in sd_root")
    return data


def export(target: Path, destination: Path, apply: bool = False) -> dict:
    data = verify(target)
    if not destination.is_dir():
        raise ValueError("Destination must be an existing directory (card root or test folder)")
    existing = {}
    for p in destination.iterdir():
        existing.setdefault(p.name.upper(), []).append(p)
    plan = {"copy": [], "unchanged": [], "conflicts": []}
    for s in data["samples"]:
        name = s["filename"]
        matches = existing.get(name, [])
        if not matches:
            plan["copy"].append(name)
        elif len(matches) == 1 and matches[0].name == name and not matches[0].is_symlink() and matches[0].is_file() and sha256(matches[0]) == s["output_sha256"]:
            plan["unchanged"].append(name)
        else:
            plan["conflicts"].append(name)
    if not apply or plan["conflicts"]:
        return plan
    needed = sum(s["bytes"] for s in data["samples"] if s["filename"] in plan["copy"])
    if shutil.disk_usage(destination).free < needed:
        raise ValueError("Insufficient free space")
    created = []
    try:
        for name in plan["copy"]:
            path = destination / name
            if any(p.name.upper() == name for p in destination.iterdir()):
                raise ValueError(f"Destination changed: {name}")
            # Exclusive creation ensures an existing exact filename is never overwritten.
            with path.open("xb") as out:
                created.append(path)
                with (target / "sd_root" / name).open("rb") as src:
                    shutil.copyfileobj(src, out)
            if sha256(path) != sha256(target / "sd_root" / name):
                raise ValueError(f"Copy verification failed: {name}")
    except Exception:
        for path in created:
            path.unlink(missing_ok=True)
        raise
    return plan
