#!/usr/bin/env python3
"""Generates the website in docs/ from the repository: version from the plugin manifest, agents
and the skills they preload from their files, counts from the folders. Texts live below.
usage: python3 tools/build_site.py          write docs/
       python3 tools/build_site.py --check  fail if docs/ differs from what would be generated
Adding a skill, agent or command without a line in the texts below is an error, so the site
cannot silently fall behind."""
import filecmp, glob, html, json, os, re, shutil, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
REPO = 'https://github.com/pierrejochem/gltf-gamedev-kit'
SITE = 'https://pierrejochem.github.io/gltf-gamedev-kit'

AGENT_TEXT = {
    'game3d-architect': 'Plans a game or a major system before any code',
    'godot-3d-developer': 'Godot 4 work: import, gameplay, multiplayer, bots',
    'web3d-developer': 'Browser games with three.js, Babylon.js or PlayCanvas',
    'fps-character-animator': 'Shooter character animation, first and third person',
    'gltf-loader-engineer': 'Loaders and renderers in any language',
    'asset-pipeline-optimizer': 'Smaller, faster models and asset budgets',
    'game-playtester': 'Runs the game and reports with evidence. Cannot edit files',
    'gltf-qa-reviewer': 'Read-only review of assets and loader changes',
    'game-repo-analyst': 'Learns an existing game repository',
}
SKILL_TEXT = {
    'game-architecture': 'Engines, multiplayer, level design, maps, physics, AI, bots, procedural generation, camera, saves',
    'fps-character-animation': 'Locomotion blending, aim offsets, IK, recoil, viewmodels',
    'godot-gltf': 'Import rules, runtime loading, and gameplay scripts tested in Godot',
    'web3d-gltf': 'three.js, Babylon.js, PlayCanvas, and the model viewer',
    'gltf-format': 'GLB layout, accessors, extensions, an inspection tool',
    'gltf-runtime': 'Transforms, animation, skinning, culling, PBR shading',
    'gltf-asset-pipeline': 'Compression choices, budgets, a budget check for CI',
    'game-playtest': 'Runs Godot and browser games, drives input, takes screenshots',
    'learn-game-repo': 'Scans a repository and writes a project profile',
    'game-director': 'Starts broad requests: detects the project, picks the right skill, defines done',
    'game-dev-best-practices': 'Code structure, game feel, accessibility, performance, release',
    'shaders-vfx': 'Lighting math, effect recipes, Godot, three.js and WGSL syntax',
    'game-ui-audio': 'HUD, menus, gamepad focus, mixing, 3D sound, music',
}
COMMAND_TEXT = {
    'learn-game': 'Writes a profile of your game repository',
    'playtest': 'Runs the game and reports with screenshots',
    'review-game': 'Read-only review of your changes',
    'check-assets': 'Checks GLB files against budgets',
}
KNOWLEDGE = [
    ('glTF and GLB', 'Binary layout, accessors, materials, animation data and extensions. An inspection tool and a meshopt decoder checked against meshoptimizer.'),
    ('Godot 4', 'Import rules, runtime loading, and ready scripts: first-person controller, animation blending, hitscan, saves, threaded loading, open-world streaming, audio.'),
    ('Multiplayer', 'Prediction, reconciliation, rollback, packet acks, matchmaking, dedicated servers, anti-cheat. Godot player, spawner and interpolation scripts tested between several processes under lag.'),
    ('Bots', 'Bots that use the same inputs as players, with human-like aim, skill levels, memory and goal selection. Also useful as automated playtesters.'),
    ('Level design', 'Blockout process, guiding the player, combat spaces, multiplayer maps. A tool that measures sightlines, route timings, chokepoints and spawn safety.'),
    ('Engines', 'Godot, Unreal, Unity, Bevy and the browser engines compared as of December 2026, with guidance on choosing.'),
    ('Shaders and effects', 'Lighting and colour math, effect recipes, and syntax for Godot, three.js and WebGPU.'),
    ('Interface and sound', 'HUD scaling, gamepad focus, world markers, accessibility, mixing, 3D sound and music transitions.'),
    ('Proof that it works', 'A Godot project check and smoke run, a browser smoke test, a lag proxy, and an asset budget check.'),
]
SINGLE_PROMPTS = [
    ('Get to know a project', '/learn-game'),
    ('Plan a game', 'Use the game3d-architect agent: plan a 4v4 arena shooter for the browser. Engine choice, netcode model, tick rate, bandwidth per player, and milestones that are each playable.'),
    ('Pick an engine', 'We are three people making a stylized co-op game for PC and Switch. Godot, Unity or Unreal? Give the deciding factors and a one-week prototype to settle it.'),
    ('Character movement', "Use the godot-3d-developer agent: add first-person movement to player.tscn with the kit's controller, jump height 1.2 m, then playtest it."),
    ('Animation', "Use the fps-character-animator agent: my character's feet slide when strafing. Blend idle, walk and run by speed and fix the sliding."),
    ('Multiplayer', 'Make this a 2-player online game with a dedicated server. My own player must feel instant at 150 ms ping. Prove it with the lag proxy.'),
    ('Bots', 'Add bots that fill empty slots, with easy, normal and hard levels. They must use the same input path as players. Show win rates between the levels.'),
    ('Level design', 'Here is my blockout as a top-down grid. Check sightlines, time to first contact, chokepoints and spawn safety, and suggest three changes.'),
    ('Browser game', 'Use the web3d-developer agent: load hero.glb in three.js with meshopt and KTX2 support and cross-fade Walk to Run in 0.2 s.'),
    ('Shaders', 'My material is pink in the exported build but fine in the editor. Find out why.'),
    ('HUD and sound', 'Design the HUD for a shooter that works with gamepad and touch, and set up audio buses with volume sliders.'),
    ('Asset size', 'Use the asset-pipeline-optimizer agent: assets/models is 180 MB. Get the web build under 40 MB without visible loss and add a budget check to CI.'),
    ('Your own loader', 'Use the gltf-loader-engineer agent: my C++ loader shows skinned meshes exploded. Check my joint matrices against the reference math.'),
    ('Proof', '/playtest jumping and landing'), ('Review', '/review-game'), ('Asset budgets', '/check-assets assets/models'),
]
TEAM_PROMPTS = [
    ('Feature from plan to proof', """Add online co-op for 4 players to this Godot project. Work as a team:
1. game3d-architect: choose the authority model and write the plan with risks.
2. godot-3d-developer: implement it from the kit's network scripts.
3. game-playtester: test with a server and two clients through the lag proxy.
Stop after step 1 and show me the plan before any code changes."""),
    ('New character, in parallel', """We are adding a new enemy from models/raider.glb. In parallel:
- asset-pipeline-optimizer: check it against our budgets and make a web version.
- fps-character-animator: list the clips we need and design the locomotion and hit reactions.
- godot-3d-developer: import it and wire up navigation and the animation tree.
Then game-playtester runs the level and reports with screenshots."""),
    ('New map', """Design a 5v5 map for our shooter. game3d-architect proposes a three-lane layout as a grid and runs the level analysis (timings, sightlines, chokes, spawns). godot-3d-developer builds the blockout from modular pieces. game-playtester runs it and reports where players can get stuck."""),
    ('Release check, in parallel', """We want to ship on Friday. In parallel and read-only:
- gltf-qa-reviewer: review all changes since the last tag.
- asset-pipeline-optimizer: run the budget check on every model.
- game-playtester: smoke-test desktop and phone viewport sizes.
Then give me one go / no-go list, ordered by severity, with evidence for each item."""),
    ('Take over an existing game', """game-repo-analyst: learn this repository and write the profile. Then game3d-architect: from that profile, list the five biggest technical risks and what to fix first."""),
]

def frontmatter(path):
    text = open(path, encoding='utf-8').read()
    block = re.match(r'---\n(.*?)\n---\n', text, re.S).group(1)
    data, key = {}, None
    for line in block.split('\n'):
        m = re.match(r'([\w-]+):\s*(.*)', line)
        if m: key = m.group(1); data[key] = m.group(2) or []
        elif key and line.strip().startswith('- '): data[key].append(line.strip()[2:])
    return data

def facts():
    version = json.load(open('.claude-plugin/plugin.json'))['version']
    skills = sorted(os.path.basename(os.path.dirname(p)) for p in glob.glob('skills/*/SKILL.md'))
    agents = {os.path.basename(p)[:-3]: frontmatter(p).get('skills', []) for p in sorted(glob.glob('agents/*.md'))}
    commands = sorted(os.path.basename(p)[:-3] for p in glob.glob('commands/*.md'))
    missing = [n for n in skills if n not in SKILL_TEXT] + [n for n in agents if n not in AGENT_TEXT] + [n for n in commands if n not in COMMAND_TEXT]
    extra = [n for n in list(SKILL_TEXT) + list(AGENT_TEXT) + list(COMMAND_TEXT) if n not in skills and n not in agents and n not in commands]
    if missing or extra: sys.exit(f'tools/build_site.py texts out of date. Add: {missing}. Remove: {extra}')
    return version, skills, agents, commands

def page(version, title, desc, current, body):
    nav = [('index.html', 'Overview'), ('prompts.html', 'Prompts'), ('tested.html', 'Tested'), ('viewer/', 'Viewer')]
    links = ''.join(f'<a href="{h}"' + (' aria-current="page"' if h == current else '') + f'>{t}</a>' for h, t in nav)
    return f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<meta name="description" content="{desc}">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{desc}">
<meta property="og:image" content="{SITE}/assets/social.png">
<meta property="og:type" content="website">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="assets/icon.svg" type="image/svg+xml">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Chakra+Petch:wght@600;700&family=IBM+Plex+Mono:wght@400;500;600&family=IBM+Plex+Sans:wght@400;500;600&display=swap" rel="stylesheet">
<link rel="stylesheet" href="assets/site.css">
</head>
<body>
<header class="bar"><div class="wrap">
<a class="brand" href="index.html"><img src="assets/icon.svg" alt=""><span>glTF Game Dev Kit</span></a>
<nav aria-label="Site">{links}<a href="{REPO}">GitHub</a></nav>
</div></header>
<main>
{body}
</main>
<footer><div class="wrap">
<span>glTF Game Dev Kit {version}, MIT licence, by Pierre Jochem</span>
<span><a href="{REPO}">Source</a> &nbsp; <a href="{REPO}/releases">Releases</a> &nbsp; <a href="{REPO}/blob/main/CHANGELOG.md">Changelog</a> &nbsp; <a href="{REPO}/issues">Report a problem</a></span>
</div></footer>
<script src="assets/site.js"></script>
</body>
</html>
'''

def node(kind, name, what, children=''):
    return f'<li class="node {kind}"><span class="name"><span class="kind" aria-hidden="true"></span>{name}</span><span class="what">{what}</span>{children}</li>'

def prompt(title, text):
    return f'<div class="prompt"><h3>{title}</h3><pre class="cmd wraps">{html.escape(text)}</pre></div>'

def build():
    version, skills, agents, commands = facts()
    counts = f'{len(skills)} skills, {len(agents)} agents'
    order = [a for a in AGENT_TEXT if a in agents]
    def agent_node(a):
        kids = '<ul class="children">' + ''.join(node('skill', k, SKILL_TEXT[k]) for k in agents[a]) + '</ul>'
        return node('agent', a, AGENT_TEXT[a], kids)
    half = (len(order) + 1) // 2
    preloaded = {k for ks in agents.values() for k in ks}
    free = [s for s in SKILL_TEXT if s in skills and s not in preloaded]
    index = f'''<div class="hero"><div class="wrap">
<div class="copy">
<h1>Teach Claude Code how 3D games are built</h1>
<p class="lede">{counts} and tested reference code for glTF models, Godot 4, browser engines, multiplayer, bots and level design.</p>
<div class="actions"><a class="btn" href="#install">Install the plugin</a><a class="btn quiet" href="prompts.html">See example prompts</a></div>
</div>
<div class="stage">
<img src="assets/viewer.png" alt="The model viewer showing a test mannequin in third person, with camera and animation controls">
<div class="start"><span>Walk the test mannequin around, or open your own GLB. Files stay on your device.</span><button class="btn" type="button" data-start-viewer>Start viewer</button></div>
</div>
</div></div>

<section id="install"><div class="wrap">
<h2>Install</h2>
<p>Use one of the two ways, not both. The helper scripts need Python 3.</p>
<div class="install">
<div><h3>As a plugin, inside Claude Code</h3>
<pre class="cmd">/plugin marketplace add pierrejochem/gltf-gamedev-kit
/plugin install gltf-gamedev-kit@gltf-gamedev-kit</pre>
<p>Commands then carry the plugin name, for example <code>/gltf-gamedev-kit:learn-game</code>.</p></div>
<div><h3>With the script, on macOS or Linux</h3>
<pre class="cmd">git clone {REPO}
cd gltf-gamedev-kit
./install.sh                      # for your user
./install.sh --project ~/my-game  # or for one project</pre>
<p>It never deletes: replaced files move to <code>.claude/backup-gltf-kit/</code>. Also <code>--dry-run</code> and <code>--uninstall</code>.</p></div>
</div>
</div></section>

<section id="inside"><div class="wrap">
<h2>What you get</h2>
<p>Agents are specialists you can name in a prompt. Each one arrives with the skill listed under it and fetches others when a task needs them. Skills also load on their own when a request matches.</p>
<div class="tree sheet">
<div><h3>Agents and the skills they bring</h3><ul>{''.join(agent_node(a) for a in order[:half])}</ul></div>
<div><h3 aria-hidden="true">&nbsp;</h3><ul>{''.join(agent_node(a) for a in order[half:])}</ul>
<h3>Skills that load on their own</h3><ul>{''.join(node('skill', s, SKILL_TEXT[s]) for s in free)}</ul>
<h3>Commands</h3><ul>{''.join(node('cmdn', '/' + c, COMMAND_TEXT[c]) for c in COMMAND_TEXT)}</ul></div>
</div>
<div class="legend"><span><span class="node"><span class="kind" aria-hidden="true"></span></span>agent</span><span><span class="node skill"><span class="kind" aria-hidden="true"></span></span>skill</span><span><span class="node cmdn"><span class="kind" aria-hidden="true"></span></span>command</span></div>
</div></section>

<section id="knowledge"><div class="wrap">
<h2>What it knows</h2>
<p>Each area comes as a short guide, deeper reference files, and code that was run before it was written down.</p>
<div class="know">
{''.join(f'<div><h3>{t}</h3><p>{d}</p></div>' + chr(10) for t, d in KNOWLEDGE)}</div>
</div></section>

<section id="proof"><div class="wrap split">
<div>
<h2>Run before written</h2>
<p>The kit's code is tested on every push, including inside a real Godot 4.8. What was not run is listed just as plainly.</p>
<div class="actions"><a class="btn" href="tested.html">Read what was tested</a></div>
<p style="margin-top:2rem;color:var(--ink-soft)">It adds about 920 tokens to each Claude Code session. Everything else loads only when a task needs it.</p>
</div>
<pre class="log" aria-label="Excerpt of the test output"><span class="dim">$ python3 tools/test_godot.py --lag</span>
<span class="ok">ok</span>    walks forward (-Z) at walk speed: 5.00 m/s
<span class="ok">ok</span>    jump apex matches jump_height
<span class="ok">ok</span>    hitscan hits the wall in front
<span class="ok">ok</span>    damaged save falls back to the backup
<span class="ok">ok</span>    bot follows the navigation mesh to its goal
<span class="dim">... 41 checks</span>
LAG_PROXY delay=75ms jitter=20ms loss=0.03
NET_MOVER <span class="ok">PASS</span> predicted=-10.000 settled=-10.000
NET_OBSERVER <span class="ok">PASS</span> final_gap=0.00 m
NET_SERVER <span class="ok">PASS</span> flood_inputs_accepted=70 of 300</pre>
</div></section>
'''
    prompts = f'''<div class="page-head"><div class="wrap"><h1>Example prompts</h1>
<p>Copy one and change the details. Skills load on their own when a request matches; name an agent when you want that specialist, and say what done looks like.</p></div></div>
<section><div class="wrap"><h2>One specialist at a time</h2>
<div class="prompt-grid">{''.join(prompt(t, x) for t, x in SINGLE_PROMPTS)}</div></div></section>
<section style="padding-top:0"><div class="wrap"><h2>As a team</h2>
<p>Ask for several agents in one prompt. Say which work is independent, so it can run in parallel, and which depends on an earlier result.</p>
{''.join(prompt(t, x) for t, x in TEAM_PROMPTS)}
<div class="tips sheet"><h3>Three habits that pay off</h3>
<ul class="plain-list"><li>Ask for evidence: "show the log", "with screenshots".</li>
<li>Ask agents to stop and report before costly or irreversible steps.</li>
<li>Keep read-only roles, the reviewer and the playtester, read-only.</li></ul></div>
</div></section>
'''
    tested = '''<div class="page-head"><div class="wrap"><h1>What was tested, and what was not</h1>
<p>Every claim in the kit is either run, checked against a reference, or marked as untested. Baseline: Godot 4.8, three.js r188, Babylon.js 9.40, PlayCanvas 2.25, December 2026.</p></div></div>
<section><div class="wrap split">
<div><h2>Tested</h2>
<ul class="plain-list">
<li><strong>Algorithms.</strong> Self-tests in every skill. glTF math compared with three.js, the meshopt decoder with meshoptimizer 1.3, the random generator with the PCG reference output.</li>
<li><strong>Godot.</strong> The gameplay scripts pass 41 checks in Godot 4.8 and 4.4. A network test runs a server, a moving client and a watching client as separate processes, with a dedicated server and with a host that also plays: spawning, prediction, reconciliation, fixed-rate snapshots, interpolation and an input flood limit, also through 150 ms of lag with packet loss. Import rules, runtime loading, the extension example and the sample shader were run in 4.8.</li>
<li><strong>Browser.</strong> The three.js, Babylon.js and PlayCanvas examples and a WebGPU shader covering the GLSL-to-WGSL table ran in Chrome. The smoke test ran against the model viewer.</li>
<li><strong>Tools.</strong> The repository scan ran on Godot's demo projects, the asset check on Khronos sample models, the Godot playtest tool on a project with broken scripts, scenes and shaders.</li>
<li><strong>Agents.</strong> Fresh Claude agents followed the kit's files on real projects: <code>/learn-game</code> on Godot's platformer demo, the playtester on a project with a planted bug, which it found, and the Godot developer building a two-player online game that held up under lag. What they tripped over is fixed.</li>
<li><strong>Skill selection.</strong> Two independent Claude agents saw only the skill names and descriptions and chose a skill for 34 test messages, six of them unrelated to games. Both chose an acceptable skill, or none, for all 34. This stands in for a live session; it is not one.</li>
<li><strong>Tuning numbers.</strong> Bot skill levels and the matchmaking window were simulated; the results are in the reference files.</li>
<li><strong>Bevy.</strong> glTF loading compiles against 0.20.1.</li>
</ul></div>
<div><h2>Not tested</h2>
<ul class="plain-list">
<li>Skill selection inside a live Claude Code session with the plugin installed.</li>
<li>Unreal and Unity specifics. Those notes are compiled from their documentation; nothing was run in those engines.</li>
<li>Real phones, real GPUs and real networks.</li>
</ul>
<p style="margin-top:1rem">Budgets, genre values and tuning numbers are starting points, not standards.</p>
<h2 style="margin-top:3rem">Run the checks yourself</h2>
<pre class="cmd" style="margin-top:1rem">python3 tools/validate_kit.py
python3 tools/test_godot.py --godot /path/to/godot
python3 tools/test_godot.py --godot /path/to/godot --lag</pre>
<p style="margin-top:0.75rem;color:var(--ink-soft)">The first checks every skill, agent and command, the token budget, this website and all self-tests. GitHub Actions runs all three on every push.</p>
</div></div></section>
<section style="padding-top:0"><div class="wrap split">
<div><h2>Token cost</h2>
<p style="margin-top:0.9rem">About 920 tokens are added to every session: names and one-line descriptions. A skill's short guide loads when it triggers; reference files and code load only when read. Agents preload one or two skills and fetch others when needed. The validator enforces the budget.</p></div>
<div><h2>Sources and thanks</h2>
<p style="margin-top:0.9rem">Summaries of the <a href="https://github.com/KhronosGroup/glTF">Khronos glTF specification</a> (CC-BY 4.0), the <a href="https://github.com/godotengine/godot-docs">Godot documentation</a> and <a href="https://github.com/zeux/meshoptimizer">meshoptimizer</a>.</p>
<p style="margin-top:0.9rem">Workflow ideas, with no text or code copied, from <a href="https://github.com/donchitos/Claude-Code-Game-Studios">Claude-Code-Game-Studios</a>, <a href="https://github.com/majidmanzarpour/threejs-game-skills">threejs-game-skills</a>, <a href="https://github.com/gamedev-skills/awesome-gamedev-agent-skills">awesome-gamedev-agent-skills</a> and <a href="https://github.com/EL4CTEO/godot-skills">godot-skills</a>.</p></div>
</div></section>
'''
    return {
        'docs/index.html': page(version, 'glTF Game Dev Kit: Claude Code skills and agents for 3D games', f'A Claude Code plugin with {counts} and tested code for glTF, Godot 4, web engines, multiplayer, bots and level design.', 'index.html', index),
        'docs/prompts.html': page(version, 'Example prompts for the glTF Game Dev Kit', 'Ready-to-copy prompts for single agents and for agent teams in Claude Code.', 'prompts.html', prompts),
        'docs/tested.html': page(version, 'What was tested: glTF Game Dev Kit', 'What the glTF Game Dev Kit verified in Godot, in the browser and with trial agents, and what it did not.', 'tested.html', tested),
    }

def main():
    check = '--check' in sys.argv
    pages = build(); stale = []
    for path, text in pages.items():
        if not os.path.isfile(path) or open(path, encoding='utf-8').read() != text:
            stale.append(path)
            if not check: open(path, 'w', encoding='utf-8').write(text)
    src, dst = 'skills/web3d-gltf/assets/preview', 'docs/viewer'
    os.makedirs(dst, exist_ok=True)
    for f in sorted(os.listdir(src)):
        if not os.path.isfile(os.path.join(dst, f)) or not filecmp.cmp(os.path.join(src, f), os.path.join(dst, f), shallow=False):
            stale.append(os.path.join(dst, f))
            if not check: shutil.copy(os.path.join(src, f), dst)
    if check and stale: sys.exit(f'website out of date ({", ".join(stale)}): run python3 tools/build_site.py')
    print('up to date' if not stale else 'updated: ' + ', '.join(stale))

if __name__ == '__main__': main()
