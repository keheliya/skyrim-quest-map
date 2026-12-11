#!/usr/bin/env python3
"""Build private local dashboard data from the latest valid SSE save and game files."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from save_reader import analyze
from game_data import extract
from model import build_model

STEAM = Path.home() / '.local/share/Steam'
DEFAULT_SAVES = STEAM / 'steamapps/compatdata/489830/pfx/drive_c/users/steamuser/Documents/My Games/Skyrim Special Edition/Saves'


def choose_save(folder):
    candidates = sorted(folder.glob('*.ess'), key=lambda p: p.stat().st_mtime_ns, reverse=True)
    skipped = []
    for path in candidates:
        if not path.stat().st_size:
            skipped.append(path.name + ': empty')
            continue
        with path.open('rb') as f:
            if f.read(13) != b'TESV_SAVEGAME':
                skipped.append(path.name + ': invalid magic')
                continue
        # Do not silently hide an unsupported/corrupt newest candidate by falling
        # back to older progress: the full decoder must accept this selection.
        return path, skipped
    raise FileNotFoundError(f'No nonempty Skyrim ESS save in {folder}')


def default_game_data():
    import re
    roots = [STEAM]
    manifest = STEAM / 'steamapps/libraryfolders.vdf'
    if manifest.exists():
        roots.extend(Path(p) for p in re.findall(r'"path"\s+"([^"]+)"', manifest.read_text()))
    for root in roots:
        data = root / 'steamapps/common/Skyrim Special Edition/Data'
        if (data / 'Skyrim.esm').is_file() and (data / 'Skyrim - Interface.bsa').is_file():
            return data
    raise FileNotFoundError('Cannot find installed Skyrim masters; supply --game-data')


def atomic_text(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    handle, name = tempfile.mkstemp(dir=path.parent, prefix='.' + path.name)
    try:
        with os.fdopen(handle, 'w') as f:
            f.write(content)
        os.replace(name, path)
    finally:
        Path(name).unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument('--save', type=Path)
    group.add_argument('--save-dir', type=Path, default=DEFAULT_SAVES)
    parser.add_argument('--game-data', type=Path)
    args = parser.parse_args()
    path, skipped = (args.save, []) if args.save else choose_save(args.save_dir)
    saved = analyze(path)
    catalog = extract(args.game_data or default_game_data(), saved['meta']['fullPlugins'])
    model = build_model(saved, catalog)
    model['meta']['warnings'].extend('Skipped candidate: ' + name for name in skipped)
    if hashlib.sha256(path.read_bytes()).hexdigest() != saved['meta']['sha256']:
        raise ValueError('Save changed during analysis; previous dashboard retained')
    for name, value in [('save-evidence.json', saved), ('game-catalog.json', catalog), ('analysis.json', model)]:
        atomic_text(ROOT / 'data' / name, json.dumps(value, ensure_ascii=False, indent=2))
    encoded = json.dumps(model, ensure_ascii=False).replace('<', '\\u003c').replace('\u2028', '\\u2028').replace('\u2029', '\\u2029')
    atomic_text(ROOT / 'dist/data.js', 'window.SKYRIM_DATA = ' + encoded + ';\n')
    print(f"Analyzed {path.name}: {saved['validation']['questRecords']} quest records, {saved['validation']['statistics']} statistics")
    print(model['summary']['verdict'])
    print(f"Dashboard: {ROOT / 'dist/index.html'}")
    print('Source save hash verified unchanged: ' + saved['meta']['sha256'])


if __name__ == '__main__':
    try:
        main()
    except Exception as exc:
        print('ERROR: ' + str(exc), file=sys.stderr)
        sys.exit(1)
