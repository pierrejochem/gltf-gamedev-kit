<p align="center"><img src="assets/banner.svg" alt="glTF Game Dev Kit" width="100%"></p>
<p align="center">
<a href="https://github.com/pierrejochem/gltf-gamedev-kit/actions/workflows/validate.yml"><img src="https://github.com/pierrejochem/gltf-gamedev-kit/actions/workflows/validate.yml/badge.svg" alt="validate"></a>
<img src="https://img.shields.io/badge/version-1.18.0-7c5cff" alt="version 1.18.0">
<img src="https://img.shields.io/badge/license-MIT-ffb547" alt="MIT license">
<img src="https://img.shields.io/badge/Claude%20Code-plugin-ff5e8a" alt="Claude Code plugin">
</p>

A Claude Code plugin that teaches Claude how 3D games are built: 25 skills, 20 agents and tested
reference code for glTF models, Godot 4, browser engines, multiplayer, bots, level design,
performance, Blender and shipping.

**[Website](https://pierrejochem.github.io/gltf-gamedev-kit/)** with everything in detail:
[what you get](https://pierrejochem.github.io/gltf-gamedev-kit/#inside) |
[example prompts](https://pierrejochem.github.io/gltf-gamedev-kit/prompts.html) |
[what was tested](https://pierrejochem.github.io/gltf-gamedev-kit/tested.html) |
[live model viewer](https://pierrejochem.github.io/gltf-gamedev-kit/viewer/)

<p align="center"><a href="https://pierrejochem.github.io/gltf-gamedev-kit/viewer/"><img src="assets/preview.png" alt="Model viewer: third person, first person and inspect views" width="100%"></a></p>

## Install

Inside Claude Code:

```
/plugin marketplace add pierrejochem/gltf-gamedev-kit
/plugin install gltf-gamedev-kit@gltf-gamedev-kit
```

Or with the script (macOS, Linux; never deletes, see `./install.sh --help`):

```bash
git clone https://github.com/pierrejochem/gltf-gamedev-kit
cd gltf-gamedev-kit && ./install.sh
```

Use one of the two ways, not both. The helper scripts need Python 3.

## Try it

```
/learn-game
```
```
Make this a 2-player online game with a dedicated server. My own player must feel instant
at 150 ms ping. Prove it with the lag proxy.
```
More, for single agents and for agent teams: [example prompts](https://pierrejochem.github.io/gltf-gamedev-kit/prompts.html).

## Repository layout

| Folder | Holds |
|---|---|
| `skills/` | 25 skills: a short guide each, reference files, tested scripts |
| `agents/` | 20 specialist agents |
| `commands/` | `/learn-game`, `/playtest`, `/review-game`, `/check-assets`, `/profile`, `/release-check`, `/kit-retro`, `/kit-improve` |
| `docs/` | the website (plain HTML, no build step); published to the `gh-pages` branch on every push |
| `tools/` | validator, Godot tests, website generator, skill selection cases |

## Contributing

Issues and pull requests are welcome. Run `python3 tools/validate_kit.py` first: it checks every
skill, agent and command, the token budget, the website links and all self-tests.
History: [CHANGELOG.md](CHANGELOG.md). A release is a tag `vX.Y.Z` that matches the plugin version;
pushing it, or creating it with "Draft a new release" on GitHub, publishes
the release. Empty notes are filled from the changelog section.

## License

[MIT](LICENSE) © 2026 Pierre Jochem. The referenced specifications and tools keep their own licenses.

The viewer's sample models in `assets/preview/samples.js` keep their own licences (CC0 and CC BY 4.0,
credits in that file); the MIT licence does not cover them.
