# Design document and feature questions

Start with one page (pitch, pillars, core loop, audience, scope). Add a section only when someone
needs it to build. Update it when the game changes.

## Sections
1. Pitch: one paragraph in the tone of the game. Naming other games does not replace explaining this one.
2. Pillars (SKILL.md) and audience (players.md).
3. Play: the core loop, then each other mode.
4. Story and characters, only if the game has them; mark what is played and what is watched.
5. Look and sound, with reference images or mockups.
6. Systems and third-party SDKs.
7. Assets: art, text and audio, with effort estimates.
8. Game flow from start-up to the end, including loops.
9. Timeline and owners.
10. Later ideas, kept apart so they do not grow the scope.

## Feature questions
A "simple" feature such as a door touches most of a team. Answer before building:

| Area | Ask |
|---|---|
| Purpose | What does it do for a pillar? Do all of them work, or are some scenery? |
| Signal | How does the player tell usable, locked and decorative apart? |
| State | What opens or changes it? Can it change back? What is saved? |
| Others | AI, allies and enemies: can they use it, path through it, fit through it? |
| Multiplayer | Who sees the change, who can block whom, who has authority? |
| Loading | What happens to anyone left behind when the area unloads? |
| Feedback | Animation, sound, light, text |
| Production | Who makes, places, translates and tests it? |

## Sources (wording is the kit's own)
- Jason Bakker, https://www.gamedeveloper.com/design/a-gdd-template-for-the-indie-developer
- Liz England, https://lizengland.com/blog/2014/04/the-door-problem/
