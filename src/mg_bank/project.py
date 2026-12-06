"""Persistent library: imported source snapshots, stable addresses, reservations."""
import json
import os
import re
import shutil
import tempfile
from pathlib import Path
from .audio import EXTENSIONS, sha256
from .device import BANKS, allocate, check_address, occupied_names

MANIFEST = "library.json"


def save(root: Path, data: dict) -> None:
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=root, delete=False) as f:
        tmp = Path(f.name)
        json.dump(data, f, indent=2, ensure_ascii=False)
        f.write("\n")
    try:
        os.replace(tmp, root / MANIFEST)
    finally:
        tmp.unlink(missing_ok=True)


def init(root: Path, name: str) -> dict:
    root.mkdir(parents=True, exist_ok=True)
    if (root / MANIFEST).exists():
        raise ValueError("Library already exists")
    (root / "sources").mkdir(exist_ok=True)
    data = {"schema": 1, "name": name, "banks": BANKS.copy(), "reserved": [], "samples": []}
    save(root, data)
    return data


def load(root: Path) -> dict:
    data = json.loads((root / MANIFEST).read_text(encoding="utf-8"))
    if data.get("schema") != 1:
        raise ValueError("Unsupported library schema")
    addresses = [check_address(s["address"]) for s in data["samples"]]
    reserved = [check_address(s) for s in data["reserved"]]
    if len(set(addresses + reserved)) != len(addresses + reserved):
        raise ValueError("Duplicate or reserved sample address in library")
    for sample in data["samples"]:
        if not re.fullmatch(r"[0-9a-f]{64}", sample["sha256"]):
            raise ValueError("Invalid source hash")
        if sample["bits"] not in (8, 16):
            raise ValueError("Invalid bit depth")
        source_path(root, sample)
    return data


def source_path(root: Path, sample: dict) -> Path:
    p = (root / sample["source"]).resolve()
    if not p.is_relative_to((root / "sources").resolve()):
        raise ValueError("Source path outside library")
    return p


def reserve(root: Path, card: Path) -> list[str]:
    data = load(root)
    found = occupied_names(card)
    overlap = found & {s["address"] for s in data["samples"]}
    if overlap:
        raise ValueError("Card collides with allocated addresses: " + ", ".join(sorted(overlap)))
    data["reserved"] = sorted(set(data["reserved"]) | found)
    save(root, data)
    return sorted(found)


def add(root: Path, paths: list[Path], bank: str, bits: int = 16) -> list[dict]:
    data = load(root)
    if bits not in (8, 16):
        raise ValueError("Bit depth must be 8 or 16")
    used = set(data["reserved"]) | {s["address"] for s in data["samples"]}
    fingerprints = {(s["address"][0], s["sha256"]) for s in data["samples"]}
    candidates = set()
    for p in paths:
        if p.is_file():
            if p.suffix.lower() not in EXTENSIONS:
                raise ValueError(f"Unsupported file: {p}")
            candidates.add(p.resolve())
        elif p.is_dir():
            candidates.update(x.resolve() for x in p.rglob("*") if x.is_file() and x.suffix.lower() in EXTENSIONS and not any(part.startswith('.') for part in x.relative_to(p).parts))
        else:
            raise ValueError(f"Path not found: {p}")
    if not candidates:
        raise ValueError("No supported audio files found")
    pending = []
    for p in sorted(candidates, key=lambda x: (str(x).casefold(), str(x))):
        digest = sha256(p)
        if (bank, digest) in fingerprints:
            continue
        address = allocate(bank, used)
        used.add(address)
        fingerprints.add((bank, digest))
        stored = f"sources/{digest}{p.suffix.lower()}"
        pending.append((p, {"address": address, "title": p.stem, "original_name": p.name,
                           "source": stored, "sha256": digest, "bits": bits, "tags": [], "notes": ""}))
    for p, entry in pending:
        dest = source_path(root, entry)
        if not dest.exists():
            with tempfile.NamedTemporaryFile(dir=dest.parent, delete=False) as f:
                tmp = Path(f.name)
            try:
                shutil.copyfile(p, tmp)
                if sha256(tmp) != entry["sha256"]:
                    raise ValueError(f"Source changed during import: {p}")
                os.replace(tmp, dest)
            finally:
                tmp.unlink(missing_ok=True)
        elif sha256(dest) != entry["sha256"]:
            raise ValueError(f"Corrupt stored source: {dest}")
    entries = [entry for _, entry in pending]
    data["samples"].extend(entries)
    data["samples"].sort(key=lambda s: s["address"])
    save(root, data)
    return entries


def get_sample(data: dict, address: str) -> dict:
    check_address(address)
    for sample in data["samples"]:
        if sample["address"] == address:
            return sample
    raise ValueError(f"No sample at {address}")


def edit(root: Path, address: str, title=None, tags=None, notes=None, bits=None) -> dict:
    data = load(root)
    sample = get_sample(data, address)
    for key, value in {"title": title, "tags": tags, "notes": notes, "bits": bits}.items():
        if value is not None:
            sample[key] = value
    if sample["bits"] not in (8, 16):
        raise ValueError("Bit depth must be 8 or 16")
    save(root, data)
    return sample
