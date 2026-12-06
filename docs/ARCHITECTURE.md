# Architecture

- `device.py`: constants, address rules, deterministic allocation, occupied-address scanning.
- `audio.py`: external conversion/audition adapter, hashing, PCM validation. Keep FFmpeg subprocess details here.
- `project.py`: portable local workspace, JSON schema 1, import snapshots, reservation and metadata service.
- `build.py`: staged build, immutable output manifest, reference sheets, validation, additive export.
- `cli.py`: argument parsing and presentation only. A desktop UI should call the same service functions, not duplicate device logic.

## Invariants

1. Letter-prefixed imported addresses only; digits reserved for onboard recording.
2. Stable addresses on append; no silent renumbering. A category prefix is a logical sample grouping, not a microGranny preset bank.
3. Keep audio inputs separate from outputs; source hash verified before conversion.
4. Valid builds contain only compatible mono 22,050 Hz PCM 8/16-bit WAVs in `sd_root`.
5. Keep reference sheets and manifest off the card. Presets and recordings are not touched by export.
6. No write on dry run or collision. Single writer, local filesystem, no automatic card detection, no concurrent edits.

## GUI boundary

A future PySide6 or native macOS front end should provide a library table, prefix occupancy, source/output preview, metadata editor, conversion job status, and export diff. Wrap blocking work in cancellable worker tasks; keep all persistence and validation in core. Use an explicit command/service for any destructive operation. Do not grant GUI direct write access to the card outside export service.
