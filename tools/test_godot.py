#!/usr/bin/env python3
"""Runs the kit's GDScript against a real Godot 4 binary (headless).
usage: python3 tools/test_godot.py [--godot BIN] [--glb FILE] [--lag]
Uses a small rigged test model for the animation checks (tools/godot_tests/character.gltf,
made by tools/make_test_character.py). Also runs the kit-learning trace recorder on test scenes."""
import argparse, glob, json, os, shutil, struct, subprocess, sys, tempfile

root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ap = argparse.ArgumentParser(); ap.add_argument('--godot', default=os.environ.get('GODOT')); ap.add_argument('--glb'); ap.add_argument('--lag', action='store_true', help='run the network test through lag_proxy.py')
a = ap.parse_args()

def write_glb(path, boxes):
    """A real GLB of unit cubes; boxes are (node name, size, centre). "-col" in a name makes Godot add a collider."""
    points = [(x, y, z) for x in (-.5, .5) for y in (-.5, .5) for z in (-.5, .5)]
    faces = [0, 1, 3, 0, 3, 2, 4, 6, 7, 4, 7, 5, 0, 4, 5, 0, 5, 1, 2, 3, 7, 2, 7, 6, 0, 2, 6, 0, 6, 4, 1, 5, 7, 1, 7, 3]
    data = b''.join(struct.pack('<3f', *p) for p in points) + struct.pack(f'<{len(faces)}H', *faces)
    doc = {'asset': {'version': '2.0'}, 'scene': 0, 'scenes': [{'nodes': list(range(len(boxes)))}],
           'nodes': [{'name': n, 'mesh': 0, 'scale': list(size), 'translation': list(at)} for n, size, at in boxes],
           'meshes': [{'primitives': [{'attributes': {'POSITION': 0}, 'indices': 1}]}], 'buffers': [{'byteLength': len(data)}],
           'bufferViews': [{'buffer': 0, 'byteOffset': 0, 'byteLength': 96}, {'buffer': 0, 'byteOffset': 96, 'byteLength': 72}],
           'accessors': [{'bufferView': 0, 'componentType': 5126, 'count': 8, 'type': 'VEC3', 'min': [-.5] * 3, 'max': [.5] * 3},
                         {'bufferView': 1, 'componentType': 5123, 'count': len(faces), 'type': 'SCALAR'}]}
    text = json.dumps(doc).encode(); text += b' ' * (-len(text) % 4)
    with open(path, 'wb') as f:
        f.write(struct.pack('<4sII', b'glTF', 2, 28 + len(text) + len(data)) + struct.pack('<I4s', len(text), b'JSON') + text
                + struct.pack('<I4s', len(data), b'BIN\0') + data)

def room_scene(glb, height, table):
    """An untagged level: an imported room, and on its floor a table with a vase sunk partway into its top."""
    text = (f'[gd_scene load_steps=4 format=3]\n[ext_resource type="PackedScene" path="res://{glb}" id="1"]\n'
            '[ext_resource type="PackedScene" path="res://table.glb" id="2"]\n[sub_resource type="BoxMesh" id="3"]\n'
            'size = Vector3(0.15, 0.3, 0.15)\n[node name="Level" type="Node3D"]\n'
            f'[node name="Room" parent="." instance=ExtResource("1")]\ntransform = Transform3D(1, 0, 0, 0, 1, 0, 0, 0, 1, 0, {height}, 0)\n')
    if table:
        text += (f'[node name="Table" parent="." instance=ExtResource("2")]\ntransform = Transform3D(1, 0, 0, 0, 1, 0, 0, 0, 1, -1, {height}, 0)\n'
                 f'[node name="Vase" type="MeshInstance3D" parent="."]\ntransform = Transform3D(1, 0, 0, 0, 1, 0, 0, 0, 1, -1, {height + 0.875}, 0)\n'
                 'mesh = SubResource("3")\n')
    return text
godot = a.godot or shutil.which('godot') or shutil.which('godot4')
if not godot: sys.exit('Godot not found: pass --godot or set GODOT')
glb = a.glb or os.path.join(root, 'tools', 'godot_tests', 'character.gltf')
with tempfile.TemporaryDirectory() as tmp:
    project = os.path.join(tmp, 'project'); shutil.copytree(os.path.join(root, 'tools', 'godot_tests'), project)
    kit = os.path.join(project, 'kit'); os.makedirs(kit, exist_ok=True)
    for f in glob.glob(os.path.join(root, 'skills', 'godot-gltf', 'assets', 'gdscript', '*.gd')): shutil.copy(f, kit)
    raw = os.path.join(project, 'raw'); os.makedirs(raw, exist_ok=True)
    with open(os.path.join(raw, '.gdignore'), 'w'): pass          # loaded at runtime: keep the editor importer away
    if os.path.isfile(glb): shutil.copy(glb, os.path.join(raw, 'character.gltf'))
    for name, suffix in (('room.glb', '-col'), ('plain.glb', '')):
        write_glb(os.path.join(project, name), [('Floor' + suffix, (6, .2, 6), (0, -.1, 0)), ('Wall' + suffix, (6, 2.8, .2), (0, 1.4, -3.1)),
                                                ('Crate' + suffix, (.5, .5, .5), (2, 1.25, 0))])
    write_glb(os.path.join(project, 'table.glb'), [('Top', (1.2, .05, .8), (0, .725, 0))] +
              [(f'Leg{i}', (.06, .7, .06), (x, .35, z)) for i, (x, z) in enumerate([(-.55, -.35), (.55, -.35), (-.55, .35), (.55, .35)])])
    env = dict(os.environ, HOME=tmp, XDG_DATA_HOME=os.path.join(tmp, 'data'))
    subprocess.run([godot, '--headless', '--path', project, '--import'], stdin=subprocess.DEVNULL, capture_output=True, timeout=300, env=env)
    r = subprocess.run([godot, '--headless', '--path', project, '--script', 'res://run_tests.gd'], stdin=subprocess.DEVNULL,
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=300, env=env)
    # several processes over ENet on localhost: spawning, prediction, reconciliation, fixed-rate
    # snapshots, interpolation and server-side input limits; once with a dedicated server and
    # once with a host that also plays
    import socket, time
    def free_port():
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as probe: probe.bind(('127.0.0.1', 0)); return str(probe.getsockname()[1])
    net = [godot, '--headless', '--path', project, '--script', 'res://net_test.gd', '--']
    def start(*role_args): return subprocess.Popen(net + list(role_args), stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, env=env)
    net_out, net_ok = '', True
    for server_role in ('server', 'host'):
        port = free_port(); client_port = port; procs = [start(server_role, port)]
        if a.lag:   # clients talk to the server through a proxy: 150 ms round trip, jitter, 3% loss each way
            client_port = free_port()
            procs.append(subprocess.Popen([sys.executable, os.path.join(root, 'skills', 'game-playtest', 'scripts', 'lag_proxy.py'), client_port, port],
                                          stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True))
        try:
            time.sleep(2)
            clients = [start('mover', client_port), start('observer', client_port)]
            out = [c.communicate(timeout=150)[0] for c in clients] + [procs[0].communicate(timeout=60)[0]]
        except subprocess.TimeoutExpired:
            out = ['NET_TIMEOUT']
        finally:
            for p in procs + (clients if 'clients' in dir() else []):
                if p.poll() is None: p.terminate()
            if a.lag: out.append(procs[1].communicate(timeout=10)[0])
        text = '\n'.join(out); net_out += f'[{server_role}]\n' + text + '\n'
        net_ok = net_ok and all(k in text for k in ('NET_MOVER PASS', 'NET_OBSERVER PASS', 'NET_SERVER PASS'))
    # the trace recorder on real scenes, judged by the real checks
    learning = os.path.join(root, 'skills', 'kit-learning', 'scripts')
    crate = ('floating', 'Room/Crate', 'gap 1.000')
    # variant: findings, checks that must say NOT TESTED (all others must not), warnings, ground
    expected = {
        'faulty': ([('doors', 'Door', 'hinge is'), ('fire', 'Flame', 'beside its fuel'), ('floating', 'Crate', 'gap 1.000')], [], [], 0),
        'fixed': ([], [], [], 0),
        'extra': ([('doors', 'Door', "overlaps 'Block'"), ('floating', 'Blob', 'gap 1.000'), ('floating', 'Book', 'gap'),
                   ('floating', 'Lamp', 'without a mount'), ('motion', 'Walker', "'left_foot' slides"),
                   ('motion', 'Walker', "'right_foot' slides")], [], [], 0),
        'gaps': ([], ['doors', 'motion'], ['Door has no kit_limit', 'Ghost has no Skeleton3D'], 0),
        'nocollider': ([], ['doors'], ['Hatch is in kit_door but has no visible mesh', 'no collider under'], 0),
        'hover': ([('motion', 'Walker', 'floats')], [], ['no collider under'], 0),
        'void': ([], ['motion'], ['nothing is under Walker'], 0),
        'room': ([crate], ['doors', 'fire', 'motion'], ['no kit_ groups', 'Table: 5 meshes with no collider'], 0),
        'basement': ([crate], ['doors', 'fire', 'motion'], ['no kit_ groups', 'Room is too large to be one prop', 'floor taken to be', 'Table: 5 meshes with no collider'], -5),
    }
    trace_out, trace_ok = '', True
    for variant, (want, want_untested, want_warnings, ground) in expected.items():
        with open(os.path.join(project, f'trace_{variant}.tscn'), 'w') as f:
            if variant in ('room', 'basement'):
                f.write(room_scene('room.glb', 0, True) if variant == 'room' else room_scene('plain.glb', -5, True))
            else:
                f.write('[gd_scene load_steps=2 format=3]\n[ext_resource type="Script" path="res://trace_probe.gd" id="1"]\n'
                        f'[node name="Room" type="Node3D"]\nscript = ExtResource("1")\nvariant = "{variant}"\n')
        out_file = os.path.join(tmp, variant + '.json')
        try:
            rec = subprocess.run([godot, '--headless', '--fixed-fps', '60', '--path', project, '--script', os.path.join(learning, 'godot_trace.gd'), '--',
                                  '--scene', f'res://trace_{variant}.tscn', '--seconds', '3', '--out', out_file],
                                 stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=120, env=env)
            log, code = rec.stdout, rec.returncode
        except subprocess.TimeoutExpired:
            log, code = 'recorder timed out', 124
        problems = []
        warnings = [l for l in log.splitlines() if l.startswith('TRACE_WARNING')]
        if (len(warnings) != len(want_warnings) or not all(any(w in l for l in warnings) for w in want_warnings)):
            problems.append(f'warnings {warnings}')
        if code != 0 or 'SCRIPT ERROR' in log or not os.path.isfile(out_file):
            problems.append(f'recorder exit {code}:\n{log[-3000:]}')
        else:
            with open(out_file) as f:
                got_ground = json.load(f)['ground']
            if abs(got_ground - ground) > 1e-4:
                problems.append(f'ground {got_ground}')
            c = subprocess.run([sys.executable, os.path.join(learning, 'trace_check.py'), out_file, '--json'], capture_output=True, text=True)
            if c.returncode != (1 if want else 0):
                problems.append(f'trace_check exit {c.returncode}: {c.stderr}')
            if c.returncode != 2:
                result = json.loads(c.stdout)
                got = sorted((name, f['id'], f['message']) for name, r in result.items() for f in r['findings'])
                if len(got) != len(want) or any(g[:2] != w[:2] or w[2] not in g[2] for g, w in zip(got, sorted(want))):
                    problems.append(f'findings {got}')
                untested = [name for name, r in result.items() if r['status'] == 'NOT TESTED']
                if sorted(untested) != sorted(want_untested):
                    problems.append(f'not tested: {untested}')
        trace_out += f"TRACE {variant} {'FAIL ' + ' | '.join(problems) if problems else 'PASS'}\n"
        trace_ok = trace_ok and not problems
print(r.stdout[-6000:]); print(trace_out); print('\n'.join(l for l in net_out.splitlines() if l.startswith(('NET_', 'LAG_PROXY', '[')) or 'ERROR' in l))
ok = 'GODOT_TESTS PASSED' in r.stdout and net_ok and trace_ok and 'SCRIPT ERROR' not in r.stdout + net_out
sys.exit(0 if ok else 1)
