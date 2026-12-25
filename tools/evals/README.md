# Skill selection cases

`trigger_cases.json` holds user messages and the skills that would be an acceptable first choice
(`none` = no skill should load). Use it after changing any skill description.

Without a live session: give a fresh model only the skill names and descriptions plus the
messages, ask which single skill it would load for each, and compare with `accept`.
Last run (December 2026, two independent Claude agents): 34 of 34 acceptable in both.

In a live Claude Code session with the plugin installed: send a message from the list in a new
session inside a game project and watch which skill loads.
