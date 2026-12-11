# Dragonborn’s Atlas

A local, read-only Skyrim Special Edition quest map for completionists. It combines saved quest flags, executed stages, objectives, and statistics with quest definitions from your installed game. Open [the dashboard](dist/index.html) in a browser.

The dashboard maps 110 quests across ten paths: main story, Civil War, Companions, College, Thieves Guild, Dark Brotherhood, Dawnguard, Dragonborn, Daedric artifacts, and Hearthfire. Search quests or achievements, filter progress, follow branches, and select a node to inspect its evidence. Achievement cards distinguish recorded lockouts, choices to protect, and unresolved conditions. All 108 statistics from the current snapshot are available under **Save evidence → Other recorded statistics**.

## Try the included save

A real Save 56 snapshot is included with the owner's permission. **You do not need Skyrim installed to explore the demo.**

```bash
git clone https://github.com/keheliya/skyrim-quest-map.git
cd skyrim-quest-map
python3 -m http.server 8000 --bind 127.0.0.1 --directory dist
```

Open **http://localhost:8000**. You can also open `dist/index.html` directly. No build step, package installation, or account connection is required.

## Analyze your own save

Requires Python 3.10+ and system `liblz4`; no Python packages, Node build, server, account, or network connection is needed. Game definitions currently require the installed English Skyrim SE masters and `Skyrim - Interface.bsa`.

```bash
cd ~/dev/skyrim-quest-map
python3 scripts/analyze.py
xdg-open dist/index.html
```

The analyzer discovers Steam library locations and selects the newest nonempty `.ess` with Skyrim magic by modification time. Unsupported/corrupt selected saves fail explicitly. To select a specific snapshot or installation:

```bash
python3 scripts/analyze.py --save '/absolute/path/to/Save.ess' \
  --game-data '/absolute/path/to/Skyrim Special Edition/Data'
```

Re-run after saving in game, then reload the page. This is a snapshot, not a live watcher. File modification time is displayed as the snapshot date; copying a save can alter that timestamp. The source filename and hash are also retained.

## Current result

The newest valid save found during this analysis was **Save 56, dated October 28, 2026**, not a save from December 10. Character: **bamba, level 20**, ordinary vampire Orc race. The analyzer read **744 quest changeforms and 108 statistics**. The save remained unchanged, verified by SHA-256.

**No tested irreversible quest-choice lockout was found; the decoded evidence does not justify restarting.** This is a bounded assessment, not a guarantee that every achievement is obtainable. See [the detailed assessment](docs/current-assessment.md) for prevention steps and unresolved checks.

The map has 11 completed tracked quests and 3 active tracked quests. The game’s own **17 Quests Completed** statistic has a different scope; neither count is a count of Steam achievements. The first four main quests are complete, the Imperial campaign is underway, and three Daedric reward routes are completed.

## Layout

- `src/save_reader.py`: SSE v12 container, LZ4/zlib, RefIDs, QUST prefixes, statistics and globals.
- `src/game_data.py`: installed BSA strings and core ESM quest/global definitions.
- `src/model.py`: curated route graph, evidence classification and achievement rules.
- `scripts/analyze.py`: CLI, discovery, unchanged-save check and atomic output replacement.
- `dist/`: standalone HTML/CSS/JS application and the checked-in Save 56 demo data.
- `data/`: local generated evidence, catalog and presentation JSON, ignored by Git.
- `examples/save56/`: approved public save evidence, minimal quest catalog and presentation model.
- `tests/`: synthetic binary/interpretation regressions and UI logic checks.
- `docs/`: assessment, sources and implementation boundaries.

## Verification

```bash
python3 -m unittest discover -s tests -v
node --check dist/app.js
node tests/ui-smoke.cjs
```

Tests use the bundled `examples/save56` fixtures and run without Skyrim installed. On this Steam Deck, Node is also available at `/home/deck/coral-completion/.venv/lib/python3.14/site-packages/playwright/driver/node`.

Twelve Python checks cover binary boundaries, stage execution bits, graph integrity, alternate faction failure, destruction-route lockout, ambiguous Daedric endings, and the current snapshot. JavaScript checks exercise rendering, filters, evidence selection, escaping and missing-data behavior through a DOM stub. Chromium could not launch in the agent sandbox, so **browser layout and visual verification remain unperformed**; DOM-stub checks are not browser tests.

## Boundaries and privacy

This prototype supports the tested SSE v12 layout and core base/DLC quest definitions. It does not decode NPC deaths, Papyrus variables, inventory award history, transformation restoration history, every achievement condition, or Steam account unlocks. An absent quest is not proof it is available. A large stage number is not proof of success. A completed quest is not proof Steam awarded its achievement.

The bundled Save 56 snapshot is public with the owner’s permission; local filesystem paths were removed. Raw ESS files and the full extracted game catalog are not included. Local analysis writes ignored `data/*.json` files and overwrites the tracked `dist/data.js`. Review changes before publishing another snapshot, or restore the public demo with `python3 scripts/build_demo.py`. Raw saves and screenshots remain ignored. There are no remote fonts, analytics, or data requests; reference links access the web only when opened.

No console commands, save editing, or automatic gameplay actions are used. Earlier saves can often recover a missed choice without starting a new character.

## Build upon it

Start with [AGENTS.md](AGENTS.md) for architecture and interpretation rules, and [format notes](docs/format-and-sources.md) for evidence sources. Useful contributions include additional source-backed achievement checks, NPC/world-state decoding, broader save-version fixtures, accessibility improvements, and real-browser tests.

After changing interpretation rules, run `python3 scripts/build_demo.py` and the tests above so the demo matches the code. Keep “unknown” distinct from “blocked,” and include a regression test for consequential choice rules.

Original project code is available under the [MIT license](LICENSE). Skyrim and its game content belong to their respective owners; this is an unofficial companion.
