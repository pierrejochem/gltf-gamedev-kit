# Production

## Version control
- Ignore engine caches and build output; commit engine import settings.
- Large binaries in Git LFS (or a system with file locking); agree who edits a scene.
- Small commits; scenes and prefabs split so two people rarely touch one file.
- Keys, keystores and store credentials never enter the repository.

## Testing
- Unit tests for rules, maths, save/load and serialization.
- Headless simulation tests with fixed seeds; replay files for reproducing bugs.
- Smoke test each build: start, load a level, play, save, load, quit.
- Old save files stay in the test set.
- Multiplayer: test with latency, jitter and packet loss.

## Release
- Automated builds for every platform, versioned and reproducible.
- Crash reporting and logs without personal data; consent for telemetry.
- Check licences for engine, assets, fonts, audio and libraries; keep a credits file.
- Read platform and store requirements early; they change, so check the current documents.
- Have a rollback or patch plan before launch.
