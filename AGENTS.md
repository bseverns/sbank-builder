# Work order for a development agent

Treat this as a real instrument utility, not a generic converter. Read README and docs/ARCHITECTURE.md first. Run tests and inspect CLI before editing. Keep commits small. Do not change device constraints without a cited reason and hardware validation. Do not operate on the user's physical SD card, delete samples, modify presets, or renumber an address as part of automated development. Use temporary fixture directories and generated audio only. Avoid external dependencies unless a feature justifies them.

Next: implement the 0.2 probe and per-sample conversion recipe with backward-compatible manifest migration, explicit trim/gain opt-in, and tests. Then design GUI integration using existing services, not subprocess calls to CLI where Python APIs suffice. Document assumptions and unresolved hardware questions. Report tests actually run and manual hardware checks still pending.
