#!/usr/bin/env python3
"""Runs the kit's GDScript against a real Godot 4 binary (headless).
usage: python3 tools/test_godot.py [--godot BIN] [--glb FILE]
Uses a small rigged test model for the animation checks (tools/godot_tests/character.gltf,
made by tools/make_test_character.py)."""
import argparse, glob, os, shutil, subprocess, sys, tempfile

root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ap = argparse.ArgumentParser(); ap.add_argument('--godot', default=os.environ.get('GODOT')); ap.add_argument('--glb')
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
print(r.stdout[-6000:])
sys.exit(0 if 'GODOT_TESTS PASSED' in r.stdout and 'SCRIPT ERROR' not in r.stdout else 1)
