#!/usr/bin/env python3
"""Budget gate for glTF/GLB files; exit 1 on any violation. Stdlib only.
usage: python3 -I check_assets.py PATH [--max-kb N] [--max-tris N] [--max-draws N] [--max-joints N]
       [--max-texture N] [--max-texture-mb N] [--forbid EXT]... [--require-clips idle,walk] [--json]
Counts are per scene instance: a mesh used by three nodes counts three times.
Texture memory is the uncompressed RGBA8 estimate with mipmaps (width*height*4*4/3)."""
import argparse, base64, json, os, struct, sys

LIMIT = 64_000_000  # largest JSON chunk or side file read into memory

def load(p):
    """Returns (json, binary chunk or None)."""
    size = os.path.getsize(p)
    with open(p, 'rb') as f:
        head = f.read(20)
        if head[:4] != b'glTF':
            if size > LIMIT: raise ValueError('too large or not glTF')
            return json.loads(head + f.read()), None
        n = struct.unpack_from('<I', head, 12)[0]
        if n > min(size, LIMIT): raise ValueError('bad JSON chunk length')
        j = json.loads(f.read(n))
        rest = f.read(8)
        if len(rest) == 8 and rest[4:] == b'BIN\x00':
            return j, f.read(min(struct.unpack_from('<I', rest)[0], size))
        return j, None

def image_size(b):
    """(width, height) from PNG, JPEG, WebP or KTX2 header bytes, else None."""
    if b[:8] == b'\x89PNG\r\n\x1a\n': return struct.unpack_from('>II', b, 16)
    if b[:12] == b'\xabKTX 20\xbb\r\n\x1a\n': return struct.unpack_from('<II', b, 20)
    if b[:4] == b'RIFF' and b[8:12] == b'WEBP':
        kind = b[12:16]
        if kind == b'VP8X': return (int.from_bytes(b[24:27], 'little') + 1, int.from_bytes(b[27:30], 'little') + 1)
        if kind == b'VP8 ': w, h = struct.unpack_from('<HH', b, 26); return (w & 0x3fff, h & 0x3fff)
        if kind == b'VP8L': v = struct.unpack_from('<I', b, 21)[0]; return ((v & 0x3fff) + 1, ((v >> 14) & 0x3fff) + 1)
    if b[:2] == b'\xff\xd8':
        i = 2
        while i + 9 < len(b) and b[i] == 0xff:
            m = b[i + 1]
            if 0xc0 <= m <= 0xcf and m not in (0xc4, 0xc8, 0xcc):
                h, w = struct.unpack_from('>HH', b, i + 5); return (w, h)
            i += 2 + struct.unpack_from('>H', b, i + 2)[0]
    return None

def image_bytes(j, binary, img, base):
    if 'bufferView' in img:
        v = j['bufferViews'][img['bufferView']]
        buf = j['buffers'][v['buffer']]
        if 'uri' not in buf and binary is not None:
            o = v.get('byteOffset', 0); return binary[o:o + min(v['byteLength'], 65536)]
        return None
    uri = img.get('uri', '')
    if uri.startswith('data:'): return base64.b64decode(uri.split(',', 1)[1][:90000] + '==', validate=False)
    path = os.path.normpath(os.path.join(base, uri))
    if '://' in uri or not path.startswith(os.path.normpath(base) + os.sep): return None  # stay inside the asset folder
    try:
        with open(path, 'rb') as f: return f.read(65536)
    except OSError: return None

def measure(p):
    j, binary = load(p)
    acc, meshes = j.get('accessors', []), j.get('meshes', [])
    tris = draws = 0
    for node in j.get('nodes', []):
        if 'mesh' not in node: continue
        for pr in meshes[node['mesh']].get('primitives', []):
            draws += 1
            i = pr.get('indices', pr.get('attributes', {}).get('POSITION'))
            if i is None: continue
            c, mode = acc[i]['count'], pr.get('mode', 4)
            tris += c // 3 if mode == 4 else max(c - 2, 0) if mode in (5, 6) else 0
    largest, texture_bytes, unknown = 0, 0, 0
    for img in j.get('images', []):
        b = image_bytes(j, binary, img, os.path.dirname(os.path.abspath(p)))
        wh = image_size(b) if b else None
        if not wh: unknown += 1; continue
        largest = max(largest, *wh); texture_bytes += wh[0] * wh[1] * 4 * 4 // 3
    return {'kb': os.path.getsize(p) // 1024, 'triangles': tris, 'draws': draws,
            'joints': max((len(s['joints']) for s in j.get('skins', [])), default=0),
            'materials': len(j.get('materials', [])), 'images': len(j.get('images', [])),
            'largest_texture': largest, 'texture_mb': round(texture_bytes / 2**20, 1), 'unmeasured_images': unknown,
            'clips': [str(x.get('name', '')) for x in j.get('animations', [])],
            'required': j.get('extensionsRequired', [])}

def judge(m, a):
    out = []
    for key, limit, label in (('kb', a.max_kb, 'KB'), ('triangles', a.max_tris, 'triangles'), ('draws', a.max_draws, 'draw calls'),
                              ('joints', a.max_joints, 'joints'), ('largest_texture', a.max_texture, 'px texture side'),
                              ('texture_mb', a.max_texture_mb, 'MB texture memory')):
        if m[key] > limit: out.append(f'{m[key]} {label} > {limit:g}')
    out += [f'requires {x}' for x in m['required'] if x in a.forbid]
    if a.require_clips and m['joints']:
        have = [c.lower() for c in m['clips']]
        out += [f'no clip matching "{c}"' for c in a.require_clips.lower().split(',') if not any(c in h for h in have)]
    return out

def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0]); ap.add_argument('path')
    for flag, default in (('--max-kb', 10240), ('--max-tris', 100000), ('--max-draws', 50), ('--max-joints', 128),
                          ('--max-texture', 2048), ('--max-texture-mb', 128)):
        ap.add_argument(flag, type=float, default=default)
    ap.add_argument('--forbid', action='append', default=[]); ap.add_argument('--require-clips', default='')
    ap.add_argument('--json', action='store_true')
    a = ap.parse_args()
    files = [a.path] if os.path.isfile(a.path) else sorted(
        os.path.join(d, f) for d, _, fs in os.walk(a.path) for f in fs if f.lower().endswith(('.glb', '.gltf')))
    if not files: print('no glTF files found'); return 1
    bad, rows = 0, []
    for p in files:
        try: m = measure(p); issues = judge(m, a)
        except (OSError, ValueError, KeyError, IndexError, TypeError, AttributeError, struct.error) as e: m, issues = {}, [f'unreadable: {e}']
        bad += bool(issues); rows.append({'file': p, 'issues': issues, **m})
        if not a.json:
            print(('FAIL ' if issues else 'ok   ') + p + (': ' + '; '.join(issues) if issues else
                  f": {m['triangles']} tris, {m['draws']} draws, texture {m['largest_texture']} px / {m['texture_mb']} MB"))
    print(json.dumps(rows, indent=1) if a.json else f'{len(files) - bad}/{len(files)} passed')
    return 1 if bad else 0

if __name__ == '__main__': sys.exit(main())
