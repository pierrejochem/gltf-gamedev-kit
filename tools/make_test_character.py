#!/usr/bin/env python3
"""Writes tools/godot_tests/character.gltf: a two-bone skinned quad with Idle, Walk and Run clips.
Original test data for the Godot tests, so no third-party model has to be shipped."""
import base64, json, math, os, struct

pos = [(-.1, 0, 0), (.1, 0, 0), (-.1, 1, 0), (.1, 1, 0), (-.1, 2, 0), (.1, 2, 0)]
joints = [(0, 0, 0, 0)] * 2 + [(0, 1, 0, 0)] * 2 + [(1, 0, 0, 0)] * 2
weights = [(1, 0, 0, 0)] * 2 + [(.5, .5, 0, 0)] * 2 + [(1, 0, 0, 0)] * 2
indices = [0, 1, 2, 2, 1, 3, 2, 3, 4, 4, 3, 5]
ibm = [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1] + [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, -1, 0, 1]
def quat_z(deg): a = math.radians(deg) / 2; return (0, 0, math.sin(a), math.cos(a))
clips = {'Idle': (2.0, 5), 'Walk': (1.0, 25), 'Run': (0.5, 50)}          # name: (duration, swing in degrees)

chunks, views, accessors = [], [], []
def add(data, comp, kind, count, target=None, lo=None, hi=None):
    offset = sum(len(c) for c in chunks); chunks.append(data + b'\0' * (-len(data) % 4))
    views.append({'buffer': 0, 'byteOffset': offset, 'byteLength': len(data), **({'target': target} if target else {})})
    accessors.append({'bufferView': len(views) - 1, 'componentType': comp, 'type': kind, 'count': count,
                      **({'min': lo, 'max': hi} if lo else {})})
    return len(accessors) - 1
a_pos = add(b''.join(struct.pack('<3f', *p) for p in pos), 5126, 'VEC3', 6, 34962, [-.1, 0, 0], [.1, 2, 0])
a_joints = add(b''.join(struct.pack('<4B', *j) for j in joints), 5121, 'VEC4', 6, 34962)
a_weights = add(b''.join(struct.pack('<4f', *w) for w in weights), 5126, 'VEC4', 6, 34962)
a_idx = add(struct.pack('<12H', *indices), 5123, 'SCALAR', 12, 34963)
a_ibm = add(struct.pack('<32f', *ibm), 5126, 'MAT4', 2)
animations = []
for name, (duration, swing) in clips.items():
    t = add(struct.pack('<3f', 0, duration / 2, duration), 5126, 'SCALAR', 3, None, [0], [duration])
    r = add(b''.join(struct.pack('<4f', *quat_z(d)) for d in (-swing, swing, -swing)), 5126, 'VEC4', 3)
    animations.append({'name': name, 'samplers': [{'input': t, 'output': r}],
                       'channels': [{'sampler': 0, 'target': {'node': 2, 'path': 'rotation'}}]})
blob = b''.join(chunks)
gltf = {'asset': {'version': '2.0', 'generator': 'gltf-gamedev-kit test character'}, 'scene': 0, 'scenes': [{'nodes': [0, 1]}],
        'nodes': [{'name': 'Body', 'mesh': 0, 'skin': 0}, {'name': 'Hip', 'children': [2]}, {'name': 'Spine', 'translation': [0, 1, 0]}],
        'meshes': [{'primitives': [{'attributes': {'POSITION': a_pos, 'JOINTS_0': a_joints, 'WEIGHTS_0': a_weights}, 'indices': a_idx}]}],
        'skins': [{'joints': [1, 2], 'inverseBindMatrices': a_ibm, 'skeleton': 1}], 'animations': animations,
        'buffers': [{'byteLength': len(blob), 'uri': 'data:application/octet-stream;base64,' + base64.b64encode(blob).decode()}],
        'bufferViews': views, 'accessors': accessors}
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'godot_tests', 'character.gltf')
with open(out, 'w') as f: json.dump(gltf, f)
print('wrote', out)
