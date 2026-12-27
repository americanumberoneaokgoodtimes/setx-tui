<!-- gortex:communities:start -->
## Community Skills

| Area | Description | Explore |
|------|-------------|---------|
| Report | 23 symbols | `analyze(operation:"communities", id:"community-7")` |
| Relaunch Elevated | 14 symbols | `analyze(operation:"communities", id:"community-10")` |
| Rich Text Text External Call Dep Rich Align | 13 symbols | `analyze(operation:"communities", id:"community-5")` |
| Setx Write | 13 symbols | `analyze(operation:"communities", id:"community-9")` |
| Main | 11 symbols | `analyze(operation:"communities", id:"community-14")` |
| Ensure Dependencies | 8 symbols | `analyze(operation:"communities", id:"community-8")` |
| Read Key | 7 symbols | `analyze(operation:"communities", id:"community-6")` |
| Winreg | 4 symbols | `analyze(operation:"communities", id:"community-15")` |
| Rich Text Text | 3 symbols | `analyze(operation:"communities", id:"community-4")` |

<!-- gortex:communities:end -->

## Session Learnings

- **Verify `dead_code` against dynamic/callback wiring:** Functions passed to `signal.signal(...)` or stored in dispatch tables (`_LIST_KEY_ACTIONS`, `_EDIT_KEY_ACTIONS`) have zero direct call edges; confirm with a text search before removing.
- **Check both ends of input wiring:** When `_read_key` decodes a key (`home`, `end`, `pageup`, `pagedown`, `delete`, `left`, `right`), verify it is bound in the active mode handlers.
- **Preserve target state across UAC relaunch:** `_relaunch_elevated` must forward the target scope flag (`--system`) when elevating from `toggle_scope`, not just `sys.argv[1:]`.
- **Run `ruff check .` + `unittest` after edits:** `ruff` catches Python-specific rules (`PLW0602`, `PLW1510`, `RUF012`, `ISC004`) that syntax checks and graph analyzers do not surface.
