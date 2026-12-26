# Case studies

Summaries in our words of public reports; follow the link before quoting one. Causes marked
"disputed" or "partial" are not settled.

## Code and data
| Game | What happened | Cause | Guard |
|---|---|---|---|
| Dark Souls II | weapons wore out far faster at 60 fps, unfixed for about a year | wear counted per frame | time-based rates; run the same test at 30, 60, 144 |
| GTA Online (PC) | loads of several minutes for years; a player found it, then it was patched | a 10 MB JSON file parsed and de-duplicated in quadratic time | profile loading with real data sizes; sets for lookups |
| Aliens: Colonial Marines | alien behaviour degraded; a modder traced it to a misspelled name years later (effect: partial) | a class name in an .ini did not match, silently | fail loudly on unknown names; check references in CI |
| World of Warcraft, 2005 | a raid debuff spread through the whole world | pets kept it when dismissed and summoned elsewhere | list every way state can leave its area: pets, items, logout, teleport |
| Skyrim (PS3) | lag that many tied to growing save files (disputed by Bethesda) | long-running world state on a memory-limited target | cap and measure saved state; test with 100-hour saves |

Links: https://www.pcgamesn.com/dark-souls-ii-scholar-of-the-first-sin/from-software-are-finally-fixing-a-dark-souls-2-bug-that-s-hit-pc-players-for-more-than-a-year
https://www.pcgamer.com/gta-online-load-time-fix-released-shaves-off-actual-minutes-of-waiting-for-some
https://www.pcgamer.com/all-this-time-aliens-colonial-marines-stupid-ai-may-have-been-caused-by-a-single-typo
https://en.wikipedia.org/wiki/Corrupted_Blood_incident
https://kotaku.com/trying-to-explain-skyrims-awful-ps3-lag-5865381

## Online and economy
| Game | What happened | Cause | Guard |
|---|---|---|---|
| New World, 2021 | player trading switched off, more than once, over duplication | transfers that broke under lag and disconnects | one atomic server transaction with an id; test cancel and reconnect at every step |
| Diablo III, 2012; SimCity, 2013 | players could not play what they bought at launch | always-online logins and simulation met more load than planned | load test above forecast, queue, offline play where the design allows |

Links: https://www.pcgamer.com/amazon-games-switches-off-new-worlds-entire-economy-after-players-discover-duping-glitch
https://www.techspot.com/article/1461-how-blizzard-saved-diablo-3/

## Shipping
| Game | What happened | Cause | Guard |
|---|---|---|---|
| EVE Online Trinity, 2007 | the patch deleted the Windows boot.ini on some PCs | installer deleted a file without its full path | absolute paths under the game folder only; test updates on clean machines |
| Cyberpunk 2077, 2020 | removed from the PlayStation Store, refunds | weakest consoles underestimated; internal tests missed what players saw | hit budgets on the weakest target early; no launch without playtests there |
| Cities: Skylines II, 2023 | poor performance at launch | among other causes, character models without LODs (teeth alone were not it) | LOD and triangle budgets checked at import |

Links: https://www.eveonline.com/news/view/about-the-boot.ini-issue
https://www.gematsu.com/2021/01/cyberpunk-2077-cd-projekt-red-talks-commitment-to-quality-ps5-and-xbox-series-versions-launch-in-second-half-of-2021
https://www.wargamer.com/cities-skylines-2/teeth-rumors

## Projects, not just code
A study of 200 postmortems (927 problems, 1997-2019) found management and production problems
about as frequent as each other, technical problems declining, marketing and team problems rising,
and most root causes about people: https://assets.ptidej.net/Publications/Documents/IST21.doc.pdf
