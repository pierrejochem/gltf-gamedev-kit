#!/usr/bin/env python3
"""Import, load-check and smoke-run a Godot 4 project; exit 1 on any failure. Stdlib only.
usage: python3 godot_playtest.py PROJECT_DIR [--godot BIN] [--actions a,b] [--watch Node:property]
       [--scene res://x.tscn] [--frames 60] [--warmup 30] [--out DIR] [--software] [--skip-import]
Exit 0 pass, 1 the game failed a check, 2 the test was set up wrongly (unknown action or watch target).
Running a project executes its code: only use it on projects you trust."""
import argparse, collections, json, os, re, shutil, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ERROR_LINE = re.compile(r'^\s*(SCRIPT ERROR|SHADER ERROR|ERROR|USER ERROR|USER SCRIPT ERROR):')
# Printed by the engine itself while shutting down or importing; not caused by the project.
EXIT_NOISE = ('leaked at exit', 'Pages in use exist at exit', 'were leaked', 'ObjectDB instances leaked',
              'progress dialog (task)', '!tasks.has(p_task)')   # the last two: headless editor import in 4.4

def run(cmd, timeout):
    try:
        p = subprocess.run(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                           text=True, errors='replace', timeout=timeout)
        return p.returncode, p.stdout
    except subprocess.TimeoutExpired as e:
        out = e.stdout.decode(errors='replace') if isinstance(e.stdout, bytes) else (e.stdout or '')
        return 124, out + '\nERROR: timed out'

def errors(log):
    lines = log.splitlines()
    return [l.strip() for l in lines if ERROR_LINE.match(l) and not any(n in l for n in EXIT_NOISE)]

def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('project'); ap.add_argument('--godot', default=os.environ.get('GODOT'))
    ap.add_argument('--actions', default=''); ap.add_argument('--watch', default='')
    ap.add_argument('--scene', default=''); ap.add_argument('--frames', default='60'); ap.add_argument('--warmup', default='30')
    ap.add_argument('--out', default=''); ap.add_argument('--timeout', type=int, default=300)
    ap.add_argument('--software', action='store_true', help='force the OpenGL renderer (for machines without a GPU)')
    ap.add_argument('--skip-import', action='store_true')
    a = ap.parse_args()
    project = os.path.abspath(a.project)
    if not os.path.isfile(os.path.join(project, 'project.godot')):
        print('no project.godot in ' + project); return 2
    godot = a.godot or shutil.which('godot') or shutil.which('godot4')
    if not godot:
        print('Godot not found: pass --godot or set GODOT'); return 2
    out = os.path.abspath(a.out or os.path.join(project, '.claude', 'playtest'))
    os.makedirs(out, exist_ok=True)
    report = {'project': project, 'steps': [], 'failures': []}

    def step(name, cmd, required_marker=None, strict=True):
        code, log = run(cmd, a.timeout)
        with open(os.path.join(out, name + '.log'), 'w') as f: f.write(log)
        errs = errors(log)
        entry = {'step': name, 'exit': code, 'errors': errs[:30], 'error_count': len(errs)}
        if required_marker and required_marker not in log: errs.append('did not finish')
        if code == 124 or (errs and strict) or (code != 0 and not strict):
            kinds = collections.Counter(errs)
            report['failures'].append(f'{name}: ' + ('; '.join(f'{n}x {e}' for e, n in kinds.most_common(3)) or 'did not finish'))
        entry['errors'] = [f'{n}x {e}' for e, n in collections.Counter(errs).most_common(10)]
        report['steps'].append(entry)
        return code, log

    code, log = run([godot, '--version'], 30)
    report['godot'] = log.strip().splitlines()[-1] if log.strip() else 'unknown'
    base = [godot, '--path', project]
    if not a.skip_import:
        # The headless editor prints errors of its own on some versions, so import errors are
        # recorded but only a failed exit counts; broken resources are caught by load_all.
        step('import', base + ['--headless', '--import'], strict=False)
    visual = base[:]
    if not (os.environ.get('DISPLAY') or os.environ.get('WAYLAND_DISPLAY') or sys.platform in ('darwin', 'win32')):
        if shutil.which('xvfb-run'): visual = ['xvfb-run', '-a'] + base; a.software = True
        else: visual = base + ['--headless']; report['note'] = 'no display and no xvfb-run: pictures and shaders not checked'
    if a.software and '--headless' not in visual: visual += ['--rendering-driver', 'opengl3']
    visual += ['--audio-driver', 'Dummy']
    step('load_all', visual + ['--script', os.path.join(HERE, 'godot_load_all.gd')], 'LOAD_ALL_DONE')
    user = ['--out', out, '--frames', a.frames, '--warmup', a.warmup]
    for k in ('actions', 'watch', 'scene'):
        if getattr(a, k): user += ['--' + k, getattr(a, k)]
    code, log = step('smoke', visual + ['--script', os.path.join(HERE, 'godot_smoke.gd'), '--'] + user)
    m = re.search(r'^PLAYTEST_RESULT (.*)$', log, re.M)
    if m:
        report['smoke'] = json.loads(m.group(1))
        report['failures'] += ['smoke: ' + f for f in report['smoke'].get('failures', [])]
        report['setup_errors'] = report['smoke'].get('setup', [])
        before, _, during = log.partition('PLAYTEST_INPUT_START')
        report['smoke']['errors_before_input'] = len(errors(before)); report['smoke']['errors_during_input'] = len(errors(during))
    else:
        report['failures'].append('smoke: no result (crash or timeout), see smoke.log')
    report['evidence'] = out
    with open(os.path.join(out, 'report.json'), 'w') as f: json.dump(report, f, indent=2)
    print(json.dumps(report, indent=2))
    return 2 if report.get('setup_errors') else 1 if report['failures'] else 0

if __name__ == '__main__': sys.exit(main())
