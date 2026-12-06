# microgranny-bank-builder 0.1.0

A local-first instrument preparation utility for the Bastl microGranny 2 family and MG Monolith. Original recordings are immutable inputs; the SD card is a replaceable performance artifact. This is a runnable CLI skeleton, not a finished GUI or preset editor.

## Quick start (macOS)

```sh
brew install ffmpeg
cd microgranny-bank-builder
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e .
mg-bank --help
```

Python 3.10+ and FFmpeg are required; audition uses ffplay if available. No runtime Python dependencies. The build needs setuptools for editable installation. All examples use the default workspace `library`; pass `--project PATH` **before** a subcommand for additional libraries.

## First performance bank

1. Back up the complete original SD card using Finder, including presets and recordings. Do not format the card with this utility; use a compatible FAT32 card (Bastl recommends <=4 GB).
2. Create the workspace and reserve addresses already occupied on the card (read-only). Change `MICROGRANNY` to the actual mounted volume name.

```sh
mg-bank init --name 'Live textures 01'
mg-bank reserve /Volumes/MICROGRANNY
mg-bank add --bank D ~/Music/Samples/Drones
mg-bank add --bank N ~/Music/Samples/Noise
mg-bank add --bank I --bits 8 ~/Music/Samples/Impacts
mg-bank list
```

Each prefix has 36 addresses, allocated in device browsing order (0–9, A–Z). Imports recursively scan directories and copy source snapshots into the workspace, with SHA-256 checksums. Identical source bytes in the same bank are skipped; another bank may intentionally reuse them. Sorting is deterministic within an import batch. Existing allocations do not shift when adding material. A full bank rejects the whole import batch before manifest changes. Source audio is not decoded until build time. Reservations protect existing WAV filenames, not references to missing files in presets.

```sh
# Substitute the address reported by list.
mg-bank edit D0 --title 'Motor bed' --tag mechanical --tag sustained --notes 'Try reverse grain shift'
mg-bank audition D0
mg-bank build builds/live-01
mg-bank verify builds/live-01
mg-bank audition D0 --build builds/live-01
```

`build` requires a new output directory. Only successfully converted and validated builds are published. The originals are not changed, and no automatic trim, fades, gain, dynamics or loudness processing is applied. The first audio stream is downmixed/resampled by FFmpeg; output is then written with a minimal PCM WAV header. Imported samples longer than 240 seconds are rejected (conservative interpretation of Bastl's approximately four-minute guidance). Build a new version rather than overwriting an old one.

```sh
# Preview, then explicitly apply if no conflicts.
mg-bank export builds/live-01 /Volumes/MICROGRANNY
mg-bank export builds/live-01 /Volumes/MICROGRANNY --apply
```

Only the WAV files are copied; identical exact-name files are skipped and case-insensitive name conflicts block the entire operation. No files are overwritten or deleted intentionally; on ordinary copy failure the utility removes only its newly created files. Unexpected interruptions/power loss may leave partial files; recheck before retrying. The utility does not check the destination filesystem or verify that it is actually a removable card; confirm the destination path yourself. Eject the card safely and test the samples on hardware before performance. The utility never writes preset TXT files or recording slots. It does not parse preset dependencies, so do not use it to replace a preexisting card wholesale. It supports additive expansion only.

## Build layout

```text
builds/live-01/
  sd_root/       # WAV files only; copy contents, not the folder
  manifest.json  # original hashes, titles, settings, output hashes
  bank-map.csv   # sortable/printable reference
  bank-map.txt   # human-readable performance cheat sheet
```

`library/library.json` is the editable metadata record. Prefer CLI operations to manual edits. Keep the entire library folder backed up, including `sources/`. Single-writer operation only. Do not commit personal sample collections to a public repository without checking rights. No cloud service is used.

See `docs/ARCHITECTURE.md`, `docs/ROADMAP.md`, and `AGENTS.md` for extension guidance.

## Tests

```sh
PYTHONPATH=src python -m unittest discover -s tests -v
```

Integration tests skip if FFmpeg is unavailable. Physical hardware playback is not tested by software.

## Device references

- https://bastl-instruments.com/content/files/manual-microgranny-monolith.pdf — preparing samples, recording addresses, navigation and presets.
- https://bastl-instruments.com/support/helpline/microgranny — FAT32, approximate four-minute imported sample limit, card size and preset guidance.
