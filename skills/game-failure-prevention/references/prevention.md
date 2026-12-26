# Prevention by failure class

| Class | Rule | Test that catches it |
|---|---|---|
| Frame-rate dependence | gameplay in the fixed step; rates times delta | same scripted run at 30, 60, 144 fps gives the same numbers |
| Client trust, duplication | server owns items and money; every transfer is atomic and idempotent | replay, cancel, disconnect, two clients at once |
| State that travels | each effect states where it ends | leave the area every possible way while affected |
| Save loss and growth | temporary file, backup, rename; version field; size cap | kill the process while saving; load old and huge saves |
| Silent misconfiguration | unknown key or missing resource is an error | scanner; boot every level in CI |
| Algorithms that do not scale | no search inside a loop over content | time loading with ten times the content |
| Destructive file operations | delete only known files under your own folder; `${VAR:?}` | run install, update, uninstall on a clean machine |
| Weakest target | budget set and measured from the first milestone | nightly benchmark on that device (game-performance) |
| Launch load | plan above forecast, queue, degrade gracefully | load test with bots |
| Scope and schedule | cut list agreed before it is needed; a playable build each milestone | milestone review against the list |

## Incident write-up
No blame. 1. What players saw and for how long. 2. Timeline. 3. Cause, then why it was not
caught. 4. Fix. 5. The test or check added, shown failing without the fix. 6. Owner of follow-ups.
Store it in the repo and add the row to case-studies.md.
