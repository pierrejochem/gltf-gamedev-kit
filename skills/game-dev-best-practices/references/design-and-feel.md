# Design, feel, accessibility

## Design
- State the core loop in one sentence and prototype it with placeholder art.
- One new idea at a time: introduce safely, practise, combine, test.
- Change one variable per playtest; record what players did, not only what they said.
- Cut features that do not serve the core loop.

## Feel (starting values, tune by play)
- React to input on the next frame; give feedback in sound, motion and UI together.
- Coyote time and input buffering about 0.1 s each.
- Hit feedback: flash, sound, short hit stop (about 0.05 s), small camera kick.
- Camera: smooth position, never delay aiming input; make shake adjustable.
- Every player action and every failure needs a readable cause.

## Accessibility
- Rebindable controls; hold/toggle options.
- Subtitles with speaker names and adjustable size.
- Never use colour alone to carry information.
- Sliders for volume per bus, camera shake, field of view; option to reduce motion.
- Avoid more than three flashes per second.
- Difficulty or assist options where the design allows.
