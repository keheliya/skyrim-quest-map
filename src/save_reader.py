"""Read-only Skyrim Special Edition ESS evidence extraction.

QUST prefixes: xEdit/FallrimTools. Quest/objective bits: CommonLibSSE-NG.
Only the tested SSE v12 container is supported; no save writer exists here.
"""
import ctypes
import ctypes.util
import datetime
import hashlib
import struct
import zlib
from pathlib import Path


class Reader:
    def __init__(self, data, pos=0):
        self.data, self.pos = data, pos

    def take(self, size):
        if self.pos < 0 or size < 0 or self.pos + size > len(self.data):
            raise ValueError(f"Truncated input at byte {self.pos}, requested {size}")
        value = self.data[self.pos:self.pos + size]
        self.pos += size
        return value

    def number(self, fmt):
        return struct.unpack('<' + fmt, self.take(struct.calcsize('<' + fmt)))[0]

    def text(self):
        return self.take(self.number('H')).decode('utf-8', errors='replace')

    def vsval(self):
        first = self.take(1)[0]
        width = (1, 2, 3, 3)[first & 3]
        return int.from_bytes(bytes([first]) + self.take(width - 1), 'little') >> 2


def lz4_decode(data, size):
    if not 0 < size < 512 * 1024 * 1024:
        raise ValueError('Invalid or excessive uncompressed ESS size')
    library = ctypes.util.find_library('lz4')
    if not library:
        raise RuntimeError('System liblz4 is required for SSE saves')
    lib = ctypes.CDLL(library)
    lib.LZ4_decompress_safe.argtypes = [ctypes.c_char_p, ctypes.c_void_p, ctypes.c_int, ctypes.c_int]
    lib.LZ4_decompress_safe.restype = ctypes.c_int
    result = ctypes.create_string_buffer(size)
    actual = lib.LZ4_decompress_safe(data, result, len(data), size)
    if actual != size:
        raise ValueError(f'Invalid LZ4 payload: decoded {actual}, expected {size}')
    return result.raw


def quest_prefix(payload, flags):
    """Parse the verified prefix, deliberately leaving complex runtime tails alone."""
    r = Reader(payload)
    if flags & 1:
        r.take(6)
    quest_flags = r.number('H') if flags & 2 else None
    if flags & 4:
        r.take(4)
    stages, objectives = [], []
    if flags & (1 << 31):
        count = r.vsval()
        if count > 20000:
            raise ValueError('Excessive quest stage count')
        stages = [{'index': r.number('H'), 'flags': r.number('B')} for _ in range(count)]
    if flags & (1 << 29):
        count = r.vsval()
        if count > 20000:
            raise ValueError('Excessive objective count')
        objectives = [{'id': r.number('I'), 'state': r.number('I')} for _ in range(count)]
    return {
        'questFlags': quest_flags,
        'completed': bool(quest_flags is not None and quest_flags & 2),
        'failed': bool(quest_flags is not None and quest_flags & 64),
        'enabled': bool(quest_flags is not None and quest_flags & 1),
        'tracked': bool(quest_flags is not None and quest_flags & 0x800),
        'reachedStages': [s['index'] for s in stages if s['flags'] & 1],
        'stageRecords': stages,
        'objectives': objectives,
        'unparsedRuntimeBytes': len(payload) - r.pos,
    }


def analyze(path):
    path = Path(path).resolve()
    before = path.stat()
    raw = path.read_bytes()
    after = path.stat()
    if (before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns):
        raise ValueError('Save changed during read; retry after saving finishes')
    r = Reader(raw)
    if r.take(13) != b'TESV_SAVEGAME':
        raise ValueError('Not a Skyrim ESS save')
    header_size = r.number('I')
    header_end = r.pos + header_size
    version, save_number = r.number('I'), r.number('I')
    if version != 12:
        raise ValueError(f'Unsupported ESS version {version}; validated for SSE v12')
    meta = {'player': r.text(), 'level': r.number('I'), 'location': r.text(),
            'playtime': r.text(), 'race': r.text(), 'sex': r.number('H')}
    r.take(16)  # experience fields + FILETIME
    width, height = r.number('I'), r.number('I')
    compression = r.number('H')
    if r.pos != header_end or width * height > 16_000_000:
        raise ValueError('Unexpected ESS header or screenshot dimensions')
    r.take(width * height * 4)
    base = r.pos  # virtual file offsets refer to the uncompressed body here
    if compression not in (1, 2):
        raise ValueError(f'Unsupported compression {compression}')
    decoded_size, packed_size = r.number('I'), r.number('I')
    packed = r.take(packed_size)
    if r.pos != len(raw):
        raise ValueError('Unexpected bytes after compressed ESS body')
    body = lz4_decode(packed, decoded_size) if compression == 2 else zlib.decompress(packed)
    if len(body) != decoded_size:
        raise ValueError('ESS decompressed-size mismatch')
    b = Reader(body)
    form_version = b.number('B')
    plugin_size = b.number('I')
    plugin_end = b.pos + plugin_size
    plugins = [b.text() for _ in range(b.number('B'))]
    light_plugins = [b.text() for _ in range(b.number('H'))] if form_version >= 78 else []
    if b.pos != plugin_end:
        raise ValueError('Unsupported plugin-info layout')
    table = [b.number('I') for _ in range(25)]
    form_array = Reader(body, table[0] - base)
    form_count = form_array.number('I')
    if form_count > len(body) // 4:
        raise ValueError('Invalid FormID array count')
    forms = [form_array.number('I') for _ in range(form_count)]

    def refid(encoded):
        kind, value = encoded >> 22, encoded & 0x3fffff
        if kind == 0:
            if value == 0:
                return 0
            if value > len(forms):
                raise ValueError('Out-of-range FormID array reference')
            return forms[value - 1]
        if kind == 1:
            return value
        if kind == 2:
            return 0xff000000 | value
        raise ValueError('Reserved RefID kind')

    stats, global_types, globals_ = [], [], {}
    for offset, count in [(table[2], table[6]), (table[3], table[7])]:
        g = Reader(body, offset - base)
        for _ in range(count):
            typ, length = g.number('I'), g.number('I')
            payload = g.take(length)
            global_types.append(typ)
            if typ == 0:
                s = Reader(payload)
                for _ in range(s.number('I')):
                    stats.append({'name': s.text(), 'category': s.number('B'), 'value': s.number('I')})
                if s.pos != len(payload):
                    raise ValueError('Misc-statistics boundary mismatch')
            elif typ == 3:
                s = Reader(payload)
                for _ in range(s.vsval()):
                    key = f"{refid(int.from_bytes(s.take(3), 'big')):08X}"
                    globals_[key] = s.number('f')
                if s.pos != len(payload):
                    raise ValueError('Global-variable boundary mismatch')
    changes = Reader(body, table[4] - base)
    quests = {}
    for _ in range(table[9]):
        form = refid(int.from_bytes(changes.take(3), 'big'))
        change_flags = changes.number('I')
        typ, change_version = changes.number('B'), changes.number('B')
        size_type = typ >> 6
        if size_type == 3:
            raise ValueError('Unsupported changeform length encoding')
        fmt = ('B', 'H', 'I')[size_type]
        length, expanded = changes.number(fmt), changes.number(fmt)
        payload = changes.take(length)
        if typ & 63 != 8:
            continue
        if expanded:
            payload = zlib.decompress(payload)
            if len(payload) != expanded:
                raise ValueError('Quest changeform size mismatch')
        quests[f'{form:08X}'] = {**quest_prefix(payload, change_flags),
                                'changeFlags': change_flags, 'changeVersion': change_version}
    if changes.pos != table[5] - base:
        raise ValueError('Changeform table did not end at global-data boundary')
    meta.update(saveNumber=save_number, saveVersion=version, formVersion=form_version,
                sourceName=path.name, sourcePath=str(path), sha256=hashlib.sha256(raw).hexdigest(),
                bytes=len(raw), savedAt=datetime.datetime.fromtimestamp(after.st_mtime).astimezone().isoformat(),
                plugins=plugins + light_plugins, fullPlugins=plugins, lightPlugins=light_plugins,
                analyzedAt=datetime.datetime.now().astimezone().isoformat(), warnings=[])
    return {'meta': meta, 'stats': stats, 'quests': quests, 'globals': globals_,
            'validation': {'changeforms': table[9], 'questRecords': len(quests),
                           'formIds': form_count, 'statistics': len(stats),
                           'changeformBoundaryMatched': True, 'decodedBytes': len(body)}}
