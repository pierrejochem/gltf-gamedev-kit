#!/usr/bin/env python3
"""Budget gate for glTF/GLB files; exit 1 on any violation. Stdlib only.
usage: python3 -I check_assets.py PATH [--max-kb N] [--max-tris N] [--max-joints N]
       [--forbid EXT]... [--require-clips idle,walk]"""
import argparse, json, os, struct, sys

def load(p):
    with open(p, 'rb') as f:
        head = f.read(20)
        if head[:4] == b'glTF':
            n = struct.unpack_from('<I', head, 12)[0]
            if n > min(os.path.getsize(p), 32_000_000): raise ValueError('bad JSON chunk length')
            return json.loads(f.read(n))
        if os.path.getsize(p) > 32_000_000: raise ValueError('too large or not glTF')
        return json.loads(head + f.read())

def check(p, a):
    j, out = load(p), []
    acc = j.get('accessors', [])
    tris = 0
    for m in j.get('meshes', []):
        for pr in m.get('primitives', []):
            i = pr.get('indices', pr.get('attributes', {}).get('POSITION'))
            if i is None: continue
            c, mode = acc[i]['count'], pr.get('mode', 4)
            tris += c // 3 if mode == 4 else max(c - 2, 0) if mode in (5, 6) else 0
    joints = max((len(s['joints']) for s in j.get('skins', [])), default=0)
    kb = os.path.getsize(p) // 1024
    if kb > a.max_kb: out.append(f'{kb} KB > {a.max_kb}')
    if tris > a.max_tris: out.append(f'{tris} triangles > {a.max_tris}')
    if joints > a.max_joints: out.append(f'{joints} joints > {a.max_joints}')
    out += [f'requires {x}' for x in j.get('extensionsRequired', []) if x in a.forbid]
    if a.require_clips and joints:
        have = [str(x.get('name', '')).lower() for x in j.get('animations', [])]
        out += [f'no clip matching "{c}"' for c in a.require_clips.lower().split(',') if not any(c in h for h in have)]
    return out

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('path')
    ap.add_argument('--max-kb', type=int, default=10240); ap.add_argument('--max-tris', type=int, default=100000)
    ap.add_argument('--max-joints', type=int, default=128); ap.add_argument('--forbid', action='append', default=[])
    ap.add_argument('--require-clips', default='')
    a = ap.parse_args()
    files = [a.path] if os.path.isfile(a.path) else sorted(
        os.path.join(d, f) for d, _, fs in os.walk(a.path) for f in fs if f.lower().endswith(('.glb', '.gltf')))
    if not files: print('no glTF files found'); return 1
    bad = 0
    for p in files:
        try: issues = check(p, a)
        except (OSError, ValueError, KeyError, IndexError, TypeError, AttributeError, struct.error) as e: issues = [f'unreadable: {e}']
        if issues: bad += 1; print(f'FAIL {p}: ' + '; '.join(issues))
    print(f'{len(files) - bad}/{len(files)} passed')
    return 1 if bad else 0

if __name__ == '__main__': sys.exit(main())
