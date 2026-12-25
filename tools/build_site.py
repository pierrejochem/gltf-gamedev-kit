#!/usr/bin/env python3
"""Copies the model viewer into docs/viewer so the website serves the same files as the skill.
Run after changing skills/web3d-gltf/assets/preview. `--check` only reports whether they differ."""
import filecmp, os, shutil, sys
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
src, dst = os.path.join(root, 'skills', 'web3d-gltf', 'assets', 'preview'), os.path.join(root, 'docs', 'viewer')
stale = [f for f in os.listdir(src) if not os.path.isfile(os.path.join(dst, f)) or not filecmp.cmp(os.path.join(src, f), os.path.join(dst, f), shallow=False)]
if '--check' in sys.argv: sys.exit(f'docs/viewer is out of date ({stale}): run tools/build_site.py' if stale else 0)
os.makedirs(dst, exist_ok=True)
for f in stale: shutil.copy(os.path.join(src, f), dst)
print('updated' if stale else 'up to date', stale)
