# Roadmap

## 0.1.0 (this skeleton)
- Import snapshots, logical prefix grouping, stable addresses, source audition.
- PCM conversion, validation, verified builds, text/CSV bank map, additive export.

## 0.2 — Performance curation
- [ ] Source probe on import: duration, original format, peak, clipping, silence and mono cancellation warnings.
- [ ] Preview exact converted sound without building entire bank; cache by source hash and conversion recipe.
- [ ] Non-destructive crop/fade/gain/normalization recipes; explicitly opt-in, never automatic.
- [ ] Editable bank labels; move/remove with tombstones, conflict preview, and explicit preset reference warning.
- [ ] Six-sound scene planning sheets (human-readable only, no preset mutation).
- [ ] Hardware acceptance matrix on user's own instrument.

## 0.3 — Desktop front end
- [ ] Drag-and-drop and waveform preview, audition transport, searchable tag browser.
- [ ] Address grid with reserved/allocated/free indicators and bank fullness.
- [ ] Build history, print-friendly compact cheat sheet, safe export preview.
- [ ] macOS removable-volume detection, FAT32 and capacity warnings; no auto-formatting.

## 0.4 — Optional investigation
- [ ] Research read-only preset parsing against real backups. Do not assume TXT values are safe to edit; Bastl discourages editing externally.
- [ ] Incremental content-addressed conversion cache and manifest migration.
- [ ] Optional shared audio assets with other studio instruments via portable manifests; no required network service.
