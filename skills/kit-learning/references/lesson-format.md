# Lesson file format

A game keeps its lessons in `.claude/kit-lessons.md`. One lesson per `## ` heading, then all six fields.
A value may continue on indented lines. `lessons.py validate` rejects anything else under a heading.

```markdown
# Kit lessons

## Cup hovers over the table
- symptom: A small prop hovers above the surface it should rest on
- cause: Placed by eye; the height of the surface was never read
- fix: Height taken from the box of the supporting mesh
- evidence: trace_check floating: gap 0.110 m before, PASS after
- weak_part: agent godot-developer
- check: floating
```

| Field | Content |
|---|---|
| `symptom` | What a player sees, in words that fit any game |
| `cause` | Why it happened; `unknown` if not established |
| `fix` | What changed; `not fixed` if nothing did |
| `evidence` | What was observed: check output, screenshot, log line, the user's words |
| `weak_part` | The skill or agent of this kit that fell short, or `unknown` |
| `check` | Exactly `floating`, `drift`, `doors`, `fire`, `motion`, or `new: <what it would measure>` |

`symptom` and `check` decide what counts as a duplicate (case and punctuation aside).

## Merged output
`lessons.py merge` writes JSON: `{"version":1,"lessons":[...]}`. Each lesson has `symptom`, `check`,
lists of the distinct `cause`, `fix`, `evidence` and `weak_part` values, and `sources`, the number of
files it came from. Headings and file names are left out.

It replaces file paths, file names with a known extension, email addresses and the `--forbid` words (also
inside longer identifiers) with `[removed]`. Numbers like `1/2` and common pairs like `PASS/FAIL` stay. It cannot recognise other game, code or asset names, and a path with
spaces can leave a piece behind. Read the output before any of it goes into the kit.
