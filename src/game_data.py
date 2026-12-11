"""Extract quest definitions/localized labels from the user's installed masters.

No game assets or catalogs are downloaded or redistributed. BSA v105, ESM/ESP
record envelopes and localized STRINGS/DLSTRINGS are read directly, read-only.
"""
import hashlib
import struct
import zlib
from pathlib import Path
from save_reader import Reader, lz4_decode

CORE = ['Skyrim.esm', 'Update.esm', 'Dawnguard.esm', 'HearthFires.esm', 'Dragonborn.esm']


def strings_from_bsa(path):
    tables = {}
    with Path(path).open('rb') as f:
        magic, version, _, flags, folder_count, file_count, _, names_size, _ = struct.unpack('<4s8I', f.read(36))
        if magic != b'BSA\0' or version != 105 or flags & 0x100:
            raise ValueError('Unsupported BSA container')
        folders = [struct.unpack('<QIIQ', f.read(24)) for _ in range(folder_count)]
        entries = []
        for _, count, _, _ in folders:
            folder = f.read(f.read(1)[0]).rstrip(b'\0').decode()
            for _ in range(count):
                _, size, offset = struct.unpack('<QII', f.read(16))
                entries.append((folder, size, offset))
        names = f.read(names_size).split(b'\0')
        if len(entries) != file_count:
            raise ValueError('BSA directory count mismatch')
        for (folder, size, offset), name in zip(entries, names):
            if folder != 'strings' or b'_english.' not in name:
                continue
            f.seek(offset)
            raw = f.read(size & 0x3fffffff)
            if bool(flags & 4) != bool(size & 0x40000000):
                raw = lz4_decode(raw[4:], struct.unpack_from('<I', raw)[0])
            r = Reader(raw)
            count, text_size = r.number('I'), r.number('I')
            pairs = [(r.number('I'), r.number('I')) for _ in range(count)]
            base = r.pos
            if base + text_size != len(raw):
                raise ValueError('Localized string-table size mismatch')
            values = {}
            for key, offset in pairs:
                start = base + offset + (0 if name.endswith(b'.strings') else 4)
                end = raw.index(0, start)
                values[key] = raw[start:end].decode('utf-8', errors='replace')
            tables[name.decode()] = values
    return tables


def subrecords(raw):
    r = Reader(raw)
    override = None
    while r.pos < len(raw):
        typ, size = r.take(4).decode('ascii'), r.number('H')
        if typ == 'XXXX':
            if size != 4:
                raise ValueError('Invalid extended subrecord length')
            override = r.number('I')
            continue
        if override is not None:
            size, override = override, None
        yield typ, r.take(size)


def extract(root, loaded_plugins):
    root = Path(root)
    strings = strings_from_bsa(root / 'Skyrim - Interface.bsa')
    quests, globals_, inputs = {}, {}, {}
    for plugin in CORE:
        if plugin not in loaded_plugins:
            continue
        path = root / plugin
        raw = path.read_bytes()
        inputs[plugin] = hashlib.sha256(raw).hexdigest()
        masters = []
        localized = False

        def text(value, extension='strings'):
            if localized and len(value) == 4:
                return strings.get(plugin[:-4].lower() + '_english.' + extension, {}).get(struct.unpack('<I', value)[0], '')
            return value.rstrip(b'\0').decode('utf-8', errors='replace')

        def walk(start, end):
            nonlocal masters, localized
            pos = start
            while pos < end:
                typ = raw[pos:pos + 4]
                size = struct.unpack_from('<I', raw, pos + 4)[0]
                if typ == b'GRUP':
                    if size < 24 or pos + size > end:
                        raise ValueError('Invalid ESM group size')
                    walk(pos + 24, pos + size)
                    pos += size
                    continue
                flags, form_id = struct.unpack_from('<II', raw, pos + 8)
                payload = raw[pos + 24:pos + 24 + size]
                pos += 24 + size
                if pos > end:
                    raise ValueError('Record exceeds group')
                if typ not in (b'TES4', b'QUST', b'GLOB'):
                    continue
                if flags & 0x40000:
                    expected = struct.unpack_from('<I', payload)[0]
                    payload = zlib.decompress(payload[4:])
                    if len(payload) != expected:
                        raise ValueError('Compressed ESM record size mismatch')
                fields = list(subrecords(payload))
                if typ == b'TES4':
                    masters = [v.rstrip(b'\0').decode() for k, v in fields if k == 'MAST']
                    localized = bool(flags & 0x80)
                    continue
                origins = masters + [plugin]
                origin = origins[form_id >> 24]
                runtime = loaded_plugins.index(origin) << 24 | form_id & 0xffffff
                key = f'{runtime:08X}'
                editor_id = next((v.rstrip(b'\0').decode() for k, v in fields if k == 'EDID'), '')
                if typ == b'GLOB':
                    globals_[key] = {'id': editor_id, 'origin': origin}
                    continue
                record = {'formId': key, 'id': editor_id, 'name': '', 'origin': origin,
                          'definition': plugin, 'stages': [], 'objectives': []}
                stage, objective = None, None
                for k, value in fields:
                    if k == 'FULL':
                        record['name'] = text(value)
                    elif k == 'INDX':
                        stage = {'index': struct.unpack_from('<H', value)[0], 'flags': value[2], 'logs': []}
                        record['stages'].append(stage)
                    elif k == 'CNAM' and stage is not None:
                        stage['logs'].append(text(value, 'dlstrings'))
                    elif k == 'QOBJ':
                        objective = {'id': struct.unpack_from('<H', value)[0], 'text': ''}
                        record['objectives'].append(objective)
                    elif k == 'NNAM' and objective is not None:
                        objective['text'] = text(value)
                quests[key] = record
        walk(0, len(raw))
    return {'quests': quests, 'globals': globals_, 'inputs': inputs}
