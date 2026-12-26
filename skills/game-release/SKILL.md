---
name: game-release
description: Use when shipping: CI export, versioning, Steam, itch.io, mobile stores, web deploy, signing, crash reports, launch checks.
---

# Release

| Need | File |
|---|---|
| Stores and hosting, signing, secrets | references/stores.md |
| Launch checklist, crash reports, telemetry, patching | references/launch.md |
| Godot export in GitHub Actions | assets/godot-export.yml |

## Rules
1. Builds come from CI from a tag, never from a laptop.
2. Secrets live in the CI store. Never commit keys, keystores or `.godot/export_credentials.cfg`.
3. Smoke-test the exported build, not the editor: start it, load a level, quit.
4. Uploading to a store or publishing is the user's decision: prepare it, then ask.
5. Keep the symbols of every shipped build so crashes can be read.
