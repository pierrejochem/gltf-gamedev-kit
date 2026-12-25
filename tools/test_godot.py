#!/usr/bin/env python3
"""Runs the kit's GDScript against a real Godot 4 binary (headless).
usage: python3 tools/test_godot.py [--godot BIN] [--glb FILE] [--lag]
Uses a small rigged test model for the animation checks (tools/godot_tests/character.gltf,
made by tools/make_test_character.py)."""
import argparse, glob, os, shutil, subprocess, sys, tempfile

root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ap = argparse.ArgumentParser(); ap.add_argument('--godot', default=os.environ.get('GODOT')); ap.add_argument('--glb'); ap.add_argument('--lag', action='store_true', help='run the network test through lag_proxy.py')
a = ap.parse_args()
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
    env = dict(os.environ, HOME=tmp, XDG_DATA_HOME=os.path.join(tmp, 'data'))
    subprocess.run([godot, '--headless', '--path', project, '--import'], stdin=subprocess.DEVNULL, capture_output=True, timeout=300, env=env)
    r = subprocess.run([godot, '--headless', '--path', project, '--script', 'res://run_tests.gd'], stdin=subprocess.DEVNULL,
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=300, env=env)
    # two processes over ENet on localhost: prediction, reconciliation, server-side input checks
    import socket, time
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as probe: probe.bind(('127.0.0.1', 0)); port = str(probe.getsockname()[1])
    net = [godot, '--headless', '--path', project, '--script', 'res://net_test.gd', '--']
    server = subprocess.Popen(net + ['server', port], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, env=env)
    proxy, client_port = None, port
    if a.lag:   # the client talks to the server through a proxy: 150 ms round trip, jitter, 3% loss each way
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as probe: probe.bind(('127.0.0.1', 0)); client_port = str(probe.getsockname()[1])
        proxy = subprocess.Popen([sys.executable, os.path.join(root, 'skills', 'game-playtest', 'scripts', 'lag_proxy.py'), client_port, port],
                                 stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    try:
        time.sleep(2)
        client = subprocess.run(net + ['client', client_port], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=120, env=env)
        server_out = server.communicate(timeout=60)[0]
    finally:
        if server.poll() is None: server.kill()
        if proxy: proxy.terminate(); server_out += proxy.communicate(timeout=10)[0]
net_out = client.stdout + server_out
print(r.stdout[-6000:]); print('\n'.join(l for l in net_out.splitlines() if l.startswith(('NET_', 'LAG_PROXY')) or 'ERROR' in l))
ok = 'GODOT_TESTS PASSED' in r.stdout and 'NET_CLIENT PASS' in net_out and 'NET_SERVER PASS' in net_out and 'SCRIPT ERROR' not in r.stdout + net_out
sys.exit(0 if ok else 1)
