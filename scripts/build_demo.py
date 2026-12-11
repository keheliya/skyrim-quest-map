#!/usr/bin/env python3
"""Rebuild the public demo from the approved Save 56 fixtures, without Skyrim."""
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from model import build_model

sample = ROOT / 'examples/save56'
save = json.loads((sample / 'save-evidence.json').read_text())
catalog = json.loads((sample / 'quest-catalog.json').read_text())
model = build_model(save, catalog)
(sample / 'analysis.json').write_text(json.dumps(model, ensure_ascii=False, indent=2) + '\n')
encoded = json.dumps(model, ensure_ascii=False).replace('<', '\\u003c').replace('\u2028', '\\u2028').replace('\u2029', '\\u2029')
(ROOT / 'dist/data.js').write_text('window.SKYRIM_DATA = ' + encoded + ';\n')
print('Rebuilt Save 56 demo: dist/index.html')
