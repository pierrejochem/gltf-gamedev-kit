# Saves and settings

Functions in backticks: `scripts/game_systems.py`. Godot version: skill godot-gltf,
`assets/gdscript/save_game.gd`.

## What to save
Save the minimum that rebuilds the state: player progress, world changes that differ from the
level's default, the random seed and generator version. Not derived data, not whole scenes.
Give every persistent object a stable ID (not a node path or a memory address).
Settings (audio, controls, graphics) live in their own file and never in a save slot.

## Format
- Include `version` from the first release. On load, run migrations one step at a time
  (`migrate`); refuse saves from a newer version instead of guessing.
- Text formats (JSON) are easy to debug and diff; binary is smaller. Either way add a checksum
  so damage is detected rather than half-loaded.
- Validate on load: types, ranges, references to content that may no longer exist. Treat a save
  as untrusted input, especially if players can share them.
- Never load executable content from a save. In Godot, do not `load()` player-supplied `.tres`,
  `.res` or `.scn` files (resources can carry scripts); in Python-like tools, no pickle or eval.

## Writing safely
`save_atomic`: write to a temporary file, flush it to disk, rename it over the old save, keep
the previous one as a backup. `load_checked` falls back to the backup when the main file is damaged.
- Save from a snapshot taken at one moment; write the file on a worker thread.
- Autosave at safe points (after a fight, not during a fall); rotate a few autosave slots.
- Show an indicator while saving; consoles require it.
- Test: kill the process during a save a hundred times, fill the disk, remove write permission.

## Platforms
| Platform | Where | Note |
|---|---|---|
| Desktop | user data folder (Godot `user://`) | never the install folder |
| Web | IndexedDB for anything sizeable; localStorage only for small settings (about 5 MB, synchronous) | storage can be cleared by the browser: offer export and import |
| Console, mobile | platform save API | size quotas, cloud sync rules |
| Cloud saves | compare version and timestamp; on conflict let the player choose | never merge silently |

## Multiplayer
The server is the only writer of persistent progress. Clients send requests; the server
validates and stores. Keep an audit trail for purchases and trades.
