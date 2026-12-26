# Stores and hosting (December 2026; requirements change, read the current page)

| Target | Upload | Notes |
|---|---|---|
| Steam | `steamcmd +login <builder> +run_app_build app_build.vdf +quit` | dedicated build account; Steam Guard once interactively, keep `config.vdf` as a CI secret; do not pre-compress pack files |
| itch.io | `butler push build/ user/game:channel` | `BUTLER_API_KEY` secret |
| Google Play | AAB through the Play Developer API | new apps and updates must target API 36 since 2026-08-31 |
| Apple | Xcode archive, TestFlight, then review | needs macOS runner, certificates, privacy manifest |
| Web | static host or CDN | correct MIME types and compression; Godot threads need COOP and COEP headers; cache-bust on each release |
| Consoles | platform SDKs under NDA | approved developers only; certification takes weeks |

Age ratings (IARC and regional), privacy policy, data-safety and accessibility declarations must
match what the build does. Get legal advice for obligations; do not guess.
