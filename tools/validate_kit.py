#!/usr/bin/env python3
"""Checks every skill, agent and command, and runs the self-tests. Stdlib only."""
import glob, json, os, re, subprocess, sys
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); os.chdir(root)
errors = []
def front(p):
    text = open(p, encoding='utf-8').read()
    m = re.match(r'---\n(.*?)\n---\n', text, re.S)
    if not m: errors.append(f'{p}: no frontmatter'); return {}, text
    d, key = {}, None
    for line in m.group(1).split('\n'):
        k = re.match(r'([\w-]+):\s*(.*)', line)
        if k: key = k.group(1); d[key] = k.group(2) or []
        elif key and line.strip().startswith('- '): d[key].append(line.strip()[2:])
    return d, text
skills = {os.path.basename(os.path.dirname(p)): p for p in glob.glob('skills/*/SKILL.md')}
for name, p in skills.items():
    d, text = front(p)
    if d.get('name') != name: errors.append(f'{p}: name differs from folder')
    if not 40 <= len(d.get('description', '')) <= 1024: errors.append(f'{p}: description length')
    if 'Use ' not in d.get('description', ''): errors.append(f'{p}: description needs a "Use when"')
    if text.count('\n') > 500: errors.append(f'{p}: over 500 lines')
    for ref in re.findall(r'(?:references|scripts|assets)/[\w./-]+\.\w+', text):
        if not glob.glob(f'skills/*/{ref}'): errors.append(f'{p}: missing {ref}')
for p in glob.glob('agents/*.md'):
    d, _ = front(p)
    if d.get('name') != os.path.basename(p)[:-3]: errors.append(f'{p}: name differs from file')
    for s in d.get('skills', []):
        if s not in skills: errors.append(f'{p}: unknown skill {s}')
for p in glob.glob('commands/*.md'):
    if not front(p)[0].get('description'): errors.append(f'{p}: no description')
for p in glob.glob('.claude-plugin/*.json'): json.load(open(p))
for t in sorted(glob.glob('skills/*/scripts/selftest.py')):
    r = subprocess.run([sys.executable, 'selftest.py'], cwd=os.path.dirname(t), capture_output=True, text=True,
                       env={**os.environ, 'PYTHONDONTWRITEBYTECODE': '1'})
    if r.returncode: errors.append(f'{t}: {r.stderr.strip()[-300:]}')
for script in glob.glob('skills/*/scripts/*.py'):
    try: compile(open(script, encoding='utf-8').read(), script, 'exec')
    except SyntaxError as e: errors.append(f'{script}: {e}')
import shutil
if shutil.which('node'):
    for t in ('tools/test_motion.mjs', 'tools/test_editor.mjs'):
        r = subprocess.run(['node', t], capture_output=True, text=True)
        if r.returncode: errors.append(f'{t}: {r.stderr.strip()[-300:]}')
    for script in glob.glob('skills/*/scripts/*.mjs'):
        r = subprocess.run(['node', '--check', script], capture_output=True, text=True)
        if r.returncode: errors.append(f'{script}: {r.stderr.strip()[-200:]}')
# token budget: descriptions are loaded into every session, preloaded skills into every agent run
total = 0
for p in glob.glob('skills/*/SKILL.md') + glob.glob('agents/*.md') + glob.glob('commands/*.md'):
    d, text = front(p); n = len(d.get('description', '')); total += n
    if n > 200: errors.append(f'{p}: description {n} chars, limit 200')
    if p.startswith('agents') and len(d.get('skills', [])) > 2: errors.append(f'{p}: preload at most 2 skills')
    if p.endswith('SKILL.md') and text.count('\n') > 90: errors.append(f'{p}: over 90 lines, move detail to references/')
if total > 5200: errors.append(f'descriptions total {total} chars, budget 5200')
# golden rule: the director and every agent carry it, so no one guesses
GOLDEN = '**Golden rule: research instead of guessing.**'
for p in ['skills/game-director/SKILL.md'] + sorted(glob.glob('agents/*.md')):
    if GOLDEN not in open(p, encoding='utf-8').read(): errors.append(f'{p}: golden rule missing')
# website: local links resolve, and the viewer copy matches the skill's viewer
for page in glob.glob('docs/*.html'):
    for target in re.findall(r'(?:href|src)="([^"#:]+)(?:#[^"]*)?"', open(page, encoding='utf-8').read()):
        path = os.path.join('docs', target)
        if not (os.path.isfile(path) or os.path.isfile(os.path.join(path, 'index.html'))): errors.append(f'{page}: broken link {target}')
r = subprocess.run([sys.executable, 'tools/build_site.py', '--check'], capture_output=True, text=True)
if r.returncode: errors.append(r.stderr.strip())
# example prompts: name only what exists, and show every agent and command
import html as _html
shown = _html.unescape(open('docs/prompts.html', encoding='utf-8').read()) if os.path.exists('docs/prompts.html') else ''
agent_names = {os.path.basename(p)[:-3] for p in glob.glob('agents/*.md')}
command_names = {os.path.basename(p)[:-3] for p in glob.glob('commands/*.md')}
blocks = ' '.join(re.findall(r'<pre class="cmd wraps">(.*?)</pre>', shown, re.S))
for a in sorted(agent_names - set(re.findall(r'[\w-]+', blocks))): errors.append(f'docs/prompts.html: no prompt uses agent {a}')
for c in sorted(command_names - set(re.findall(r'(?<![\w/])/([a-z][\w-]+)', blocks))): errors.append(f'docs/prompts.html: no prompt uses command /{c}')
for a in sorted(set(re.findall(r'\b([a-z0-9]+(?:-[a-z0-9]+)*-(?:engineer|developer|designer|animator|analyst|architect|optimizer|playtester|reviewer|artist))\b', blocks)) - agent_names): errors.append(f'docs/prompts.html: unknown agent {a}')
version = json.load(open('.claude-plugin/plugin.json'))['version']
readme = open('README.md', encoding='utf-8').read()
counts = f"{len(skills)} skills, {len(glob.glob('agents/*.md'))} agents"
if f'version-{version}-' not in readme: errors.append(f'README.md: version badge is not {version}')
if counts not in readme: errors.append(f'README.md: should say "{counts}"')
if f'\n## {version}\n' not in open('CHANGELOG.md', encoding='utf-8').read(): errors.append(f'CHANGELOG.md: no section for {version}')
for gd in glob.glob('skills/**/*.gd', recursive=True):
    if any(line.startswith(' ') for line in open(gd, encoding='utf-8')): errors.append(f'{gd}: indent with tabs')
print('\n'.join(errors) or f'OK: {len(skills)} skills, {len(glob.glob("agents/*.md"))} agents, {len(glob.glob("commands/*.md"))} commands')
sys.exit(1 if errors else 0)
