# Public Save 56 sample

The project owner authorized sharing this extracted snapshot so contributors can explore the dashboard and develop the interpretation rules without Skyrim installed. Character: bamba, level 20; save dated October 28, 2026. This is real gameplay data, not a synthetic or current-day playthrough.

- `save-evidence.json`: decoded quest prefixes, statistics, globals, and source metadata. The local source path is removed. The raw ESS is not included.
- `quest-catalog.json`: minimal definitions required by the curated map and saved globals; excludes full game records and stage logs.
- `analysis.json`: generated presentation model.
- `../../dist/data.js`: browser-ready version of that model.

Regenerate after changing interpretation rules:

```bash
python3 scripts/build_demo.py
```

The fixture deliberately preserves the original analysis date and source hash. It cannot validate raw ESS parsing end to end; binary unit tests cover synthetic parser cases, and analyzing a real ESS requires a local Skyrim installation.
