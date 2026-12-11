# Working on Dragonborn’s Atlas

## Purpose and context

This is the user's local Skyrim Special Edition completionist helper, built in HTML/CSS/JavaScript with a Python save analyzer. The goal is a tree visualization of quest and faction trajectories, current progress, and evidence about missable achievements—especially whether recovery requires an earlier save or another character. It is separate from Coral Ledger and the user's private `~/dev/workbench` wiki. The user authorized publication to `keheliya/skyrim-quest-map`, including their Save 56 data, on December 10, 2026. The checked-in demo and fixtures are intentionally public.

Start with `README.md`, `docs/current-assessment.md`, and `docs/format-and-sources.md`. Treat this file's snapshot notes as historical context; regenerate the analysis before making claims about a newer save.

## Current state — December 10, 2026

- The dashboard maps 110 quests across 10 story/faction paths, with search, progress filters, branching connections, evidence panels, achievement risk cards, and recorded statistics.
- The latest valid save found at implementation time was Save 56 dated October 28, 2026, not a save from December 10. Character: bamba, level 20, `OrcRaceVampire`. Ordinary vampirism does not establish Vampire Lord access.
- Extraction read 744 quest records and 108 statistics. The curated map showed 11 completed and 3 active quests; the game's own Quests Completed statistic was 17 and has a different scope.
- No tested irreversible quest-choice lockout was detected. This is not certification that every achievement remains obtainable. NPC survival, Papyrus state, reward history, and Steam unlocks remain incompletely or entirely unverified.
- The Imperial route is underway. Failed Stormcloak joining is an alternate branch, not evidence of lost shared faction achievements. Actual Season Unending is `MQ302`; do not confuse it with the similarly named internal helper `MQ102A`.
- Twelve Python tests and the JavaScript DOM-stub smoke checks passed. Chromium could not launch in the agent sandbox, so browser layout/visual checks were not completed.
- An attempt to start Python's HTTP server in the sandbox failed with a socket `PermissionError`. The user was given the terminal command below; do not assume a server is running.

## Files and commands

- `src/save_reader.py`: read-only SSE v12 ESS extraction, RefIDs, QUST prefixes, statistics, globals.
- `src/game_data.py`: installed core ESM definitions and English BSA strings.
- `src/model.py`: curated graph and source-backed achievement interpretations.
- `scripts/analyze.py`: save/game discovery, extraction, unchanged-source verification, generated output.
- `dist/index.html`, `dist/styles.css`, `dist/app.js`: buildless frontend; `dist/data.js` is the checked-in Save 56 demo, overwritten when analyzing another save.
- `data/`: generated evidence, catalog, and dashboard JSON; ignored by Git.
- `tests/`: binary/interpretation regressions and UI logic smoke checks.

Run from this directory:

```bash
python3 scripts/analyze.py
python3 -m http.server 8000 --bind 127.0.0.1 --directory dist
# Open http://localhost:8000; Ctrl+C stops the server.
```

The dashboard also works by opening `dist/index.html` directly. Re-run the analyzer after saving in game and reload the page. It is a snapshot, not a watcher. The CLI accepts `--save`, `--save-dir`, and `--game-data`; consult `--help`. Python and system liblz4 are required; there are no pip dependencies.

Default save directory:

```text
~/.local/share/Steam/steamapps/compatdata/489830/pfx/drive_c/users/steamuser/Documents/My Games/Skyrim Special Edition/Saves/
```

Validation:

```bash
python3 -m unittest discover -s tests -v
node --check dist/app.js
node tests/ui-smoke.cjs
```

Tests run against the bundled `examples/save56` fixtures without Skyrim installed. If Node is not on PATH, this machine had a binary at `/home/deck/coral-completion/.venv/lib/python3.14/site-packages/playwright/driver/node`.

## Implementation rules

- Keep the application local and read-only. Never modify a source save or use console commands. Publishing the bundled Save 56 data is authorized; review future snapshots before adding them.
- Keep local `data/*.json`, raw saves, and screenshots out of commits. `examples/save56` and `dist/data.js` are the deliberate public demo exception. Local analysis overwrites `dist/data.js`; restore the demo with `python3 scripts/build_demo.py` before an unrelated code commit.
- The CLI must work regardless of the caller’s working directory. Preserve an existing dashboard if extraction fails.
- Keep container parsing, installed-game definitions, achievement interpretation, and presentation separate.
- Missing records, initialization stages, and enabled flags do not prove a quest is active or available. Only executed-stage bits count as reached stages.
- Completed and failed flags may coexist. An excluded faction branch is not automatically an achievement lockout.
- Do not use a generic stage-number threshold to infer success. Add a source and a synthetic regression test for each consequential choice rule.
- Separate quest completion, artifact reward evidence, NPC/world-state uncertainty, and Steam achievement unlocks. Never suggest restarting merely because a check is unresolved.
- Preserve evidence and source links for conclusions. Document unsupported versions and unresolved fields explicitly.
- Use no frontend runtime dependencies or external resources unless a concrete requirement warrants changing this design.
- Run `python3 -m unittest discover -s tests -v`; after UI changes also run `node --check dist/app.js` and `node tests/ui-smoke.cjs` with generated data. A DOM stub does not validate browser layout; report that distinction honestly.
