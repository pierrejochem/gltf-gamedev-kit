---
name: game-accessibility
description: Use for game accessibility and localization: text size, subtitles, colour blindness, remapping, flash safety, translation files.
---

# Accessibility and localization

| Need | File |
|---|---|
| Requirements and numbers, review checklist | references/accessibility.md |
| Translation pipeline, plurals, fonts, right-to-left | references/localization.md |
| Check translation files | `python3 scripts/loc_check.py translations.csv` |
| Contrast, text fit, HUD layout | skill game-ui-audio |

Plan these at design time: retrofitting text scaling, remapping and string extraction costs far
more. Report what you checked by running it; guidelines are not a legal compliance check.
