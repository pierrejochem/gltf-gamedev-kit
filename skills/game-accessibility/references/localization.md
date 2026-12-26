# Localization

- No literal strings in code or scenes: keys with a context note for translators.
- Never build sentences from pieces; use named placeholders and plural rules (ICU, gettext, CLDR:
  English has two forms, Polish four, Arabic six).
- Leave room: German and others run about 30% longer, short labels far more. Test with a
  pseudo-locale ([!! Ļöñĝéŕ ţéxţ !!]) before translation.
- Fonts with fallbacks for CJK, Cyrillic, Arabic; right-to-left mirrors layout, not icons of
  real objects.
- Format numbers, dates and units by locale. Text in textures and audio needs its own pipeline.
- Godot: CSV or PO, `tr()` and `tr_n()`. Unity: Localization package. Unreal: FText and the
  Localization Dashboard. Web: ICU MessageFormat.
- CI: `loc_check.py`, plus a screenshot of every screen in the longest language.
