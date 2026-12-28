# Changelog

## [1.0.2] - 2026-12-27

### Added
- Incremental `/` filter/search mode in the variable list (`ESC` clears, `ENTER` applies).
- `PageUp`, `PageDown`, `Home`, `End`, and `Delete` key support in list mode.
- In-string cursor editing (`Left`, `Right`, `Home`, `End`, `Delete`, `Backspace`) in the edit form.
- Unit test suite (`tests/test_setx_tui.py`) covering validation, `setx`/`reg` wrappers, registry reads, and TUI state transitions.

### Fixed
- `SetxTui._select_var_by_name` now searches `_filtered_vars()` so selection restoration after saving an edit stays aligned when a `/` filter is active.
- `SetxTui._relaunch_elevated` now preserves `--system` when elevating from `toggle_scope`, so the elevated window opens directly in System scope.
- `ESC` in list mode no longer exits the application (clears active filters instead; `Q` quits).
- Resolved all `ruff` lint warnings and narrowed exception handlers in console/UTF-8 helpers.

### Changed
- Refactored `SetxTui._commit_edit`, `SetxTui._handle_list`, `SetxTui._handle_edit`, and `ensure_dependencies` into smaller, single-purpose helpers and decoupled live UI flushing (`_flush_live`).

## [1.0.1] - 2026-12-16

### Added
- `build.bat`: compiles `setx-tui.py` into a standalone `dist\setx-tui.exe` using PyInstaller (`--onefile --console`, bundles `rich`). Installs PyInstaller automatically if missing.
- README section documenting the build step.

### Changed
- Edit panel: active field (NAME or VALUE) now shows a colored background highlight (`on green` / `on yellow`) and a block cursor `█` at the insertion point. Inactive field is dimmed. The redundant "Field:" indicator row has been removed.
