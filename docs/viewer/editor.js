// The Layout workspace: Blender-style outliner, properties, viewport tools and timeline.
// Edits are a preview only: the opened file is never changed.
import * as E from './editor-core.js';

export async function createEditor({ THREE, renderer, scene, say, extras }) {
  const { TransformControls } = await import('three/addons/controls/TransformControls.js');
  const { RoomEnvironment } = await import('three/addons/environments/RoomEnvironment.js');
  const $ = id => document.getElementById(id);
  const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z);
  const el = (tag, props = {}, ...kids) => { const n = Object.assign(document.createElement(tag), props); n.append(...kids); return n; };
  const cv = renderer.domElement, DEG = 180 / Math.PI, FOV = 40;
  const infoTable = $('info');

  // ---------- state ----------
  let M = null;                 // the loaded model: { root, clips, actions, mixer, height }
  let active = false, selected = null, tool = 'select', space = 'world', tab = 'object';
  let shading = 'material', check = 'none', search = '';
  const show = { skeleton: false, wire: false, verts: false, grid: true, stats: true };
  const collapsed = new Set(), history = E.history(100), rest = new Map();
  const view = { yaw: 0.6, pitch: 0.25, dist: 4, ortho: false, target: V(0, 1, 0) };
  const persp = new THREE.PerspectiveCamera(FOV, 1, 0.02, 1000), ortho = new THREE.OrthographicCamera(-1, 1, 1, -1, -500, 1000);
  let cam = persp;
  const time = { clip: -1, t: 0, playing: true, dir: 1, fps: 30, start: 0, end: 1 };

  const env = new THREE.PMREMGenerator(renderer).fromScene(new RoomEnvironment(), 0.04).texture;
  const axes = new THREE.Group(); // X red, Z blue lines on the floor
  for (const [c, v] of [[0xc4455a, V(40, 0, 0)], [0x3f79c4, V(0, 0, 40)]]) axes.add(new THREE.Line(new THREE.BufferGeometry().setFromPoints([v.clone().negate(), v]), new THREE.LineBasicMaterial({ color: c })));
  axes.position.y = 0.001; scene.add(axes);
  let skeleton = null;
  const lamps = []; scene.traverse(n => { if (n.isLight) lamps.push(n); });
  const dots = new THREE.Points(new THREE.BufferGeometry(), new THREE.PointsMaterial({ color: 0xffb03a, size: 4, sizeAttenuation: false, depthTest: false }));
  dots.frustumCulled = false; dots.renderOrder = 3; dots.visible = false; scene.add(dots);
  const boneMark = new THREE.Points(new THREE.BufferGeometry().setFromPoints([V()]), new THREE.PointsMaterial({ color: 0xffa028, size: 11, sizeAttenuation: false, depthTest: false }));
  boneMark.renderOrder = 4; boneMark.visible = false; scene.add(boneMark);

  // ---------- materials for the shading modes ----------
  const checker = (() => {
    const c = el('canvas', { width: 512, height: 512 }), g = c.getContext('2d');
    for (let y = 0; y < 8; y++) for (let x = 0; x < 8; x++) {
      g.fillStyle = (x + y) % 2 ? '#6a6a6a' : '#b8b8b8'; g.fillRect(x * 64, y * 64, 64, 64);
      g.fillStyle = '#222'; g.font = '20px system-ui'; g.fillText('ABCDEFGH'[x] + (y + 1), x * 64 + 6, y * 64 + 24);
    }
    const t = new THREE.CanvasTexture(c); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.colorSpace = THREE.SRGBColorSpace; return t;
  })();
  const overrides = {
    wireframe: new THREE.MeshBasicMaterial({ color: 0xc8c8c8, wireframe: true }),
    solid: new THREE.MeshStandardMaterial({ color: 0xb4b4b4, roughness: 0.75, side: THREE.DoubleSide }),
    normals: new THREE.MeshNormalMaterial({ side: THREE.DoubleSide }),
    uv: new THREE.MeshBasicMaterial({ map: checker, side: THREE.DoubleSide }),
    faces: new THREE.MeshBasicMaterial({ side: THREE.DoubleSide }),
  };
  // Blender's face orientation: blue front faces, red back faces
  overrides.faces.onBeforeCompile = s => { s.fragmentShader = s.fragmentShader.replace('#include <color_fragment>', 'diffuseColor.rgb = gl_FrontFacing ? vec3(0.05,0.12,0.8) : vec3(0.8,0.04,0.04);'); };
  const wireOver = new THREE.MeshBasicMaterial({ color: 0x0b0b0b, wireframe: true });
  // selection outline, found in screen space: it needs no normals and keeps hard edges closed
  const maskMat = new THREE.MeshBasicMaterial({ color: 0xffffff, side: THREE.DoubleSide, toneMapped: false });
  const mask = new THREE.WebGLRenderTarget(1, 1), size = new THREE.Vector2(), flat = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
  const edge = new THREE.ShaderMaterial({
    transparent: true, depthTest: false, depthWrite: false,
    uniforms: { mask: { value: mask.texture }, step: { value: new THREE.Vector2() } },
    vertexShader: 'varying vec2 at; void main() { at = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }',
    fragmentShader: `uniform sampler2D mask; uniform vec2 step; varying vec2 at;
      void main() {
        if (texture2D(mask, at).r > 0.5) discard;
        float near = 0.0;
        for (int i = 0; i < 8; i++) { float a = float(i) * 0.7853981; near = max(near, texture2D(mask, at + vec2(cos(a), sin(a)) * step).r); }
        if (near < 0.5) discard;
        gl_FragColor = vec4(1.0, 0.627, 0.157, 1.0);
      }`,
  });
  const quad = new THREE.Scene(); quad.add(new THREE.Mesh(new THREE.PlaneGeometry(2, 2), edge));
  function render() {
    renderer.render(scene, cam);
    if (!outlines.length) return;
    renderer.getDrawingBufferSize(size);
    if (mask.width !== size.x || mask.height !== size.y) mask.setSize(size.x, size.y);
    edge.uniforms.step.value.set(2 * renderer.getPixelRatio() / size.x, 2 * renderer.getPixelRatio() / size.y);
    const background = scene.background, colour = renderer.getClearColor(new THREE.Color()), alpha = renderer.getClearAlpha();
    scene.background = null; renderer.setClearColor(0x000000, 1); cam.layers.set(1);
    renderer.setRenderTarget(mask); renderer.render(scene, cam); renderer.setRenderTarget(null);
    cam.layers.set(0); scene.background = background; renderer.setClearColor(colour, alpha);
    renderer.autoClear = false; renderer.render(quad, flat); renderer.autoClear = true;
  }

  const meshes = () => { const out = []; M?.root.traverse(n => { if (n.isMesh && !n.userData.helper) out.push(n); }); return out; };
  // a second drawing of a mesh that follows its skin and morphs
  function ghost(mesh, material) {
    if (mesh.isInstancedMesh) return null;
    const g = mesh.isSkinnedMesh ? new THREE.SkinnedMesh(mesh.geometry, material) : new THREE.Mesh(mesh.geometry, material);
    if (mesh.isSkinnedMesh) g.bind(mesh.skeleton, mesh.bindMatrix);
    if (mesh.morphTargetInfluences) { g.morphTargetInfluences = mesh.morphTargetInfluences; g.morphTargetDictionary = mesh.morphTargetDictionary; }
    g.userData.helper = true; g.frustumCulled = false; g.raycast = () => {}; mesh.add(g); return g;
  }
  let ghosts = [], outlines = [];
  const drop = list => { for (const g of list) g.removeFromParent(); list.length = 0; };
  function paint() {
    if (!M) return;
    drop(ghosts);
    const override = !active ? null : check !== 'none' ? overrides[check] : overrides[shading] || null;
    for (const m of meshes()) {
      m.userData.original ||= m.material;
      m.material = override ? (Array.isArray(m.userData.original) ? m.userData.original.map(() => override) : override) : m.userData.original;
      if (active && show.wire) ghosts.push(ghost(m, wireOver));
    }
    ghosts = ghosts.filter(Boolean);
    const studio = active && shading === 'material' && check === 'none';
    scene.environment = studio ? env : null;
    lamps.forEach(l => { l.visible = !studio; }); // the studio environment lights the material preview by itself
    renderer.toneMapping = active && shading === 'rendered' && check === 'none' ? THREE.AgXToneMapping : THREE.NoToneMapping;
  }
  function paintSelection() {
    drop(outlines); boneMark.visible = false; dots.visible = false;
    if (!active || !selected) return;
    selected.traverse(n => { if (n.isMesh && !n.userData.helper && n.visible) outlines.push(ghost(n, maskMat)); });
    outlines = outlines.filter(Boolean);
    for (const g of outlines) g.layers.set(1); // drawn only into the outline mask
    boneMark.visible = !selected.isMesh && !outlines.length;
  }

  // ---------- transform gizmo ----------
  const gizmo = new TransformControls(persp, cv);
  const gizmoHelper = gizmo.getHelper(); scene.add(gizmoHelper); gizmo.enabled = false; gizmoHelper.visible = false;
  const snapshot = o => ({ p: o.position.clone(), q: o.quaternion.clone(), s: o.scale.clone() });
  const restore = (o, s) => { o.position.copy(s.p); o.quaternion.copy(s.q); o.scale.copy(s.s); o.updateMatrixWorld(true); };
  const same = (a, b) => a.p.distanceTo(b.p) < 1e-7 && a.q.angleTo(b.q) < 1e-7 && a.s.distanceTo(b.s) < 1e-7;
  function commit(o, before) {
    const after = snapshot(o);
    if (same(before, after)) return;
    history.push({ undo: () => restore(o, before), redo: () => restore(o, after) });
    drawProperties();
  }
  let dragFrom = null;
  gizmo.addEventListener('mouseDown', () => { dragFrom = selected && snapshot(selected); setPlaying(false); });
  gizmo.addEventListener('mouseUp', () => { if (dragFrom && selected) commit(selected, dragFrom); dragFrom = null; });
  gizmo.addEventListener('objectChange', () => { if (tab === 'object') drawProperties(); });
  function syncGizmo() {
    const on = active && tool !== 'select' && !!selected && !modal;
    gizmo.enabled = on; gizmoHelper.visible = on;
    if (on) { gizmo.attach(selected); gizmo.setMode(tool); gizmo.setSpace(tool === 'scale' ? 'local' : space); } else gizmo.detach();
    for (const b of $('tools').children) b.setAttribute('aria-pressed', b.dataset.tool === tool);
  }
  const setTool = t => { tool = t; syncGizmo(); };

  // ---------- modal G / R / S, as in Blender ----------
  let modal = null, pointer = [0, 0];
  const screenOf = p => { const r = cv.getBoundingClientRect(), v = p.clone().project(cam); return [r.left + (v.x + 1) / 2 * r.width, r.top + (1 - v.y) / 2 * r.height]; };
  function startModal(op) {
    if (!selected) return say('Select something first: click it, or use the outliner.');
    if (modal) cancelModal();
    setPlaying(false); selected.updateMatrixWorld(true);
    modal = { op, axis: null, text: '', o: selected, before: snapshot(selected), from: [...pointer], centre: screenOf(selected.getWorldPosition(V())) };
    syncGizmo(); applyModal();
  }
  function applyModal() {
    const { o, op, axis, before, from, centre } = modal, n = parseFloat(modal.text);
    restore(o, before);
    const unit = axis && V(axis === 'x' ? 1 : 0, axis === 'y' ? 1 : 0, axis === 'z' ? 1 : 0);
    const parentQ = o.parent.getWorldQuaternion(new THREE.Quaternion());
    if (op === 'translate') {
      const at = o.getWorldPosition(V()), r = cv.getBoundingClientRect();
      const perPixel = 2 * Math.tan(FOV / 2 / DEG) * (view.ortho ? view.dist : cam.position.distanceTo(at)) / r.height;
      let d = V((pointer[0] - from[0]) * perPixel, (from[1] - pointer[1]) * perPixel, 0).applyQuaternion(cam.quaternion);
      if (unit) d = unit.multiplyScalar(isNaN(n) ? d.dot(unit) : n); else if (!isNaN(n)) d = V(n, 0, 0);
      o.position.copy(o.parent.worldToLocal(at.add(d)));
    } else if (op === 'rotate') {
      const angle = isNaN(n) ? Math.atan2(centre[1] - pointer[1], pointer[0] - centre[0]) - Math.atan2(centre[1] - from[1], from[0] - centre[0]) : n / DEG;
      const about = unit || V(0, 0, 1).applyQuaternion(cam.quaternion);
      const turn = new THREE.Quaternion().setFromAxisAngle(about, angle);
      o.quaternion.premultiply(parentQ).premultiply(turn).premultiply(parentQ.invert());
    } else {
      const span = p => Math.max(8, Math.hypot(p[0] - centre[0], p[1] - centre[1]));
      const f = isNaN(n) ? span(pointer) / span(from) : n;
      if (axis) o.scale[axis] *= f; else o.scale.multiplyScalar(f);
    }
    o.updateMatrixWorld(true);
    say(`${{ translate: 'Move', rotate: 'Rotate', scale: 'Scale' }[op]}${axis ? ' along ' + axis.toUpperCase() : ''} ${modal.text}  ·  X Y Z lock an axis, type a value, Enter or click applies, Esc cancels`);
    if (tab === 'object') drawProperties();
  }
  function endModal(keepIt) {
    const m = modal; if (!m) return;
    modal = null; say('');
    if (keepIt) commit(m.o, m.before); else restore(m.o, m.before);
    syncGizmo(); drawProperties();
  }
  const cancelModal = () => endModal(false);

  // ---------- selection and visibility ----------
  function select(o, reveal = true) {
    if (modal) cancelModal();
    selected = o;
    if (o && reveal) { const path = E.pathTo(treeOf(M.root), o.uuid); path?.forEach(id => collapsed.delete(id)); }
    paintSelection(); syncGizmo(); drawOutliner(); drawProperties();
    $('outliner').querySelector('[aria-selected=true]')?.scrollIntoView({ block: 'nearest' });
  }
  const typeOf = o => o.isSkinnedMesh ? 'Skinned mesh' : o.isMesh ? 'Mesh' : o.isBone ? 'Bone' : o.isCamera ? 'Camera' : o.isLight ? 'Light' : o === M.root ? 'Scene' : 'Empty';
  const icon = o => o.isMesh ? '▲' : o.isBone ? '◆' : o.isCamera ? '◘' : o.isLight ? '✦' : '○';
  const nameOf = o => o.name || (o === M.root ? 'Scene' : typeOf(o));
  const treeOf = o => ({ id: o.uuid, name: nameOf(o), o, children: o.children.filter(c => !c.userData.helper).map(treeOf) });
  function drawOutliner() {
    const list = M ? E.rows(treeOf(M.root), collapsed, search) : [];
    $('outliner').replaceChildren(...list.slice(0, 1500).map(({ node, depth }) => {
      const o = node.o;
      const fold = el('button', { className: 'fold', textContent: node.children.length ? (collapsed.has(node.id) && !search ? '▸' : '▾') : '', ariaLabel: 'Expand or collapse ' + node.name, tabIndex: node.children.length ? 0 : -1 });
      fold.onclick = () => { collapsed.has(node.id) ? collapsed.delete(node.id) : collapsed.add(node.id); drawOutliner(); };
      const pick = el('button', { className: 'row-name' }, el('i', { textContent: icon(o), className: o.isMesh ? 'mesh' : o.isBone ? 'bone' : '' }), node.name);
      pick.onclick = () => select(o, false); pick.ondblclick = () => frame(o);
      const eye = el('button', { className: 'eye', textContent: o.visible ? '👁' : '–', ariaLabel: (o.visible ? 'Hide ' : 'Show ') + node.name });
      eye.onclick = () => { o.visible = !o.visible; paintSelection(); drawOutliner(); };
      const row = el('div', { className: 'orow' }, fold, pick, eye);
      row.style.paddingLeft = depth * 12 + 'px'; row.setAttribute('role', 'treeitem'); row.setAttribute('aria-selected', String(o === selected));
      return row;
    }));
    if (list.length > 1500) $('outliner').append(el('p', { textContent: `${list.length - 1500} more rows: search to narrow.` }));
  }

  // ---------- properties ----------
  const table = pairs => el('table', {}, ...pairs.map(([k, v]) => el('tr', {}, el('td', { textContent: k }), el('td', { textContent: v }))));
  const fmt = v => (Math.abs(v) < 5e-5 ? 0 : v).toFixed(3);
  const vec = v => `${fmt(v.x)}, ${fmt(v.y)}, ${fmt(v.z)}`;
  function vectorFields(title, values, step, apply) {
    return el('fieldset', {}, el('legend', { textContent: title }), ...['X', 'Y', 'Z'].map((a, i) => {
      const input = el('input', { type: 'number', step, value: +values[i].toFixed(4) });
      input.onchange = () => { const x = input.valueAsNumber; if (Number.isFinite(x)) { setPlaying(false); const before = snapshot(selected); apply('xyz'[i], x); selected.updateMatrixWorld(true); commit(selected, before); } };
      return el('label', {}, el('b', { textContent: a, className: 'ax-' + a }), input);
    }));
  }
  const check_ = (label, value, set) => { const input = el('input', { type: 'checkbox', checked: value }); input.onchange = () => set(input.checked); return el('label', { className: 'check' }, input, label); };
  const slider = (label, value, max, set) => { const input = el('input', { type: 'range', min: 0, max, step: 0.01, value }), out = el('output', { textContent: value.toFixed(2) }); input.oninput = () => { set(+input.value); out.textContent = (+input.value).toFixed(2); }; return el('label', { className: 'slide' }, label, input, out); };
  const pane = {
    object() {
      if (!selected) return [el('p', { textContent: 'Nothing selected. Click the model or a row in the outliner.' })];
      const o = selected, e = o.rotation;
      const reset = el('button', { textContent: 'Reset transform' }); reset.onclick = () => resetTransform('all');
      return [el('h3', { textContent: nameOf(o) }), table([['Type', typeOf(o)], ['Parent', o.parent && o !== M.root ? nameOf(o.parent) : 'none'], ['Children', o.children.filter(c => !c.userData.helper).length]]),
        vectorFields('Location', o.position.toArray(), 0.01, (k, x) => { o.position[k] = x; }),
        vectorFields('Rotation °', [e.x * DEG, e.y * DEG, e.z * DEG], 1, (k, x) => { o.rotation[k] = x / DEG; }),
        vectorFields('Scale', o.scale.toArray(), 0.01, (k, x) => { o.scale[k] = x; }),
        check_('Visible', o.visible, v => { o.visible = v; paintSelection(); drawOutliner(); }), reset,
        el('p', { textContent: 'glTF axes: Y is up. Preview only; scrubbing the timeline overwrites animated channels.' })];
    },
    data() {
      if (!selected) return [el('p', { textContent: 'Select a mesh or a bone.' })];
      const o = selected;
      if (o.isMesh) {
        const g = o.geometry, n = g.attributes.position.count;
        g.boundingBox || g.computeBoundingBox();
        const out = [table([['Vertices', n.toLocaleString()], ['Triangles', Math.round((g.index?.count ?? n) / 3).toLocaleString()], ['Attributes', Object.keys(g.attributes).join(', ')],
          ['Indexed', g.index ? `yes, ${g.index.array.BYTES_PER_ELEMENT * 8} bit` : 'no'], ['Local size', vec(g.boundingBox.getSize(V()))], ['Morph targets', g.morphAttributes.position?.length || 0], ['Skin joints', o.skeleton?.bones.length || 0]])];
        for (const [name, i] of Object.entries(o.morphTargetDictionary || {}).slice(0, 64)) out.push(slider(name, o.morphTargetInfluences[i], 1, v => { o.morphTargetInfluences[i] = v; }));
        return out;
      }
      const world = o.getWorldPosition(V()), q = new THREE.Euler().setFromQuaternion(o.getWorldQuaternion(new THREE.Quaternion()));
      return [table([['Local position', vec(o.position)], ['Local rotation °', vec(V(o.rotation.x, o.rotation.y, o.rotation.z).multiplyScalar(DEG))],
        ['World position', vec(world)], ['World rotation °', vec(V(q.x, q.y, q.z).multiplyScalar(DEG))], ['Child bones', o.children.filter(c => c.isBone).length]])];
    },
    material() {
      const list = selected?.isMesh ? [selected.userData.original || selected.material].flat() : [...new Set(meshes().flatMap(m => [m.userData.original || m.material].flat()))];
      return list.slice(0, 24).flatMap(m => {
        const maps = [['Base colour', m.map], ['Normal', m.normalMap], ['Metal/rough', m.roughnessMap], ['Occlusion', m.aoMap], ['Emissive', m.emissiveMap]].filter(([, t]) => t);
        const out = [el('h3', { textContent: m.name || 'material' }), table([['Base colour', m.color ? '#' + m.color.getHexString() : 'none'], ['Alpha', m.transparent ? 'blend' : m.alphaTest ? 'mask ' + m.alphaTest : 'opaque'],
          ...maps.map(([k, t]) => [k + ' map', t.image ? `${t.image.width}×${t.image.height}, ${{ 1000: 'repeat', 1001: 'clamp', 1002: 'mirror' }[t.wrapS]}` : 'loading'])])];
        if (m.metalness !== undefined) out.push(slider('Metallic', m.metalness, 1, v => { m.metalness = v; }), slider('Roughness', m.roughness, 1, v => { m.roughness = v; }));
        if (m.normalMap) { const full = m.userData.normalScale ||= m.normalScale.clone(); out.push(slider('Normal strength', m.normalScale.x / (full.x || 1), 2, v => { m.normalScale.set(full.x * v, full.y * v); })); }
        out.push(check_('Double sided', m.side === THREE.DoubleSide, v => { m.side = v ? THREE.DoubleSide : THREE.FrontSide; m.needsUpdate = true; }));
        return out;
      });
    },
    animation() {
      const clip = M.clips[time.clip];
      if (!clip) return [el('p', { textContent: 'This model has no animation clips.' })];
      const by = {}; let keys = 0;
      for (const t of clip.tracks) { const p = THREE.PropertyBinding.parseTrackName(t.name).propertyName; by[p] = (by[p] || 0) + 1; keys += t.times.length; }
      const modes = [...new Set(clip.tracks.map(t => t.createInterpolant.isInterpolantFactoryMethodGLTFCubicSpline ? 'cubic spline' : t.getInterpolation() === THREE.InterpolateDiscrete ? 'step' : 'linear'))];
      return [el('h3', { textContent: clip.name || 'clip ' + time.clip }), table([['Length', `${clip.duration.toFixed(3)} s, ${E.frameOf(clip.duration, time.fps)} frames`], ['Channels', clip.tracks.length],
        ...Object.entries(by).map(([k, v]) => [' ' + ({ quaternion: 'rotation', position: 'translation', morphTargetInfluences: 'weights' }[k] || k), v]), ['Keys', keys.toLocaleString()], ['Interpolation', modes.join(', ')]])];
    },
    model() { return [infoTable]; },
  };
  function drawProperties() {
    if (!M || !active) return;
    if (document.activeElement?.closest('#props') && document.activeElement.type === 'range') return;
    $('props').replaceChildren(...pane[tab]());
    for (const b of $('ptabs').children) b.setAttribute('aria-selected', String(b.dataset.tab === tab));
  }
  for (const b of $('ptabs').children) b.onclick = () => { tab = b.dataset.tab; drawProperties(); };

  // ---------- camera ----------
  function updateCamera() {
    const r = cv.getBoundingClientRect(), aspect = r.width / Math.max(1, r.height);
    const { yaw, pitch, dist, target } = view;
    const dir = V(Math.sin(yaw) * Math.cos(pitch), Math.sin(pitch), Math.cos(yaw) * Math.cos(pitch));
    cam = view.ortho ? ortho : persp;
    cam.position.copy(target).addScaledVector(dir, dist);
    cam.up.set(0, 1, 0); if (Math.abs(Math.cos(pitch)) < 1e-4) cam.up.set(-Math.sin(yaw), 0, -Math.cos(yaw)).multiplyScalar(Math.sign(pitch)); // looking straight down or up
    cam.lookAt(target);
    if (view.ortho) { const h = dist * Math.tan(FOV / 2 / DEG); Object.assign(ortho, { left: -h * aspect, right: h * aspect, top: h, bottom: -h }); }
    else persp.aspect = aspect;
    cam.updateProjectionMatrix(); cam.updateMatrixWorld();
    gizmo.camera = cam;
  }
  function frame(o) {
    if (!o) return;
    const box = new THREE.Box3().setFromObject(o, true);
    if (box.isEmpty()) box.setFromCenterAndSize(o.getWorldPosition(V()), V(1, 1, 1).multiplyScalar(M.height * 0.15));
    const size = box.getSize(V()), r = cv.getBoundingClientRect(), aspect = r.width / Math.max(1, r.height);
    box.getCenter(view.target);
    view.dist = Math.max(size.y, size.x / aspect, size.z / aspect, M.height * 0.1) / (2 * Math.tan(FOV / 2 / DEG)) * 1.45;
  }
  const setView = name => { const v = E.VIEWS[name]; view.yaw = v.yaw; view.pitch = v.pitch; view.ortho = true; };
  const orbit = (dx, dy) => { view.yaw -= dx * 0.008; view.pitch = THREE.MathUtils.clamp(view.pitch + dy * 0.006, -Math.PI / 2, Math.PI / 2); if (view.ortho && E.viewName(view.yaw, view.pitch, true).startsWith('User')) view.ortho = false; };
  const zoom = f => { view.dist = THREE.MathUtils.clamp(view.dist * f, M.height * 0.05, M.height * 20); };
  function pan(dx, dy) {
    const k = 2 * view.dist * Math.tan(FOV / 2 / DEG) / cv.getBoundingClientRect().height;
    view.target.addScaledVector(V(1, 0, 0).applyQuaternion(cam.quaternion), -dx * k).addScaledVector(V(0, 1, 0).applyQuaternion(cam.quaternion), dy * k);
  }

  // navigation gizmo, top right: click an axis for that view, drag to orbit
  const nav = $('nav'), ng = nav.getContext('2d');
  const AXES = [['X', '#e8556a', V(1, 0, 0), 'right'], ['Y', '#8bc34a', V(0, 1, 0), 'top'], ['Z', '#4c8fe0', V(0, 0, 1), 'front'], ['', '#7a3b45', V(-1, 0, 0), 'left'], ['', '#4d6338', V(0, -1, 0), 'bottom'], ['', '#34557a', V(0, 0, -1), 'back']];
  let balls = [];
  function drawNav() {
    const inv = cam.quaternion.clone().invert();
    balls = AXES.map(([label, color, dir, name]) => { const p = dir.clone().applyQuaternion(inv); return { x: 45 + p.x * 33, y: 45 - p.y * 33, z: p.z, label, color, name }; }).sort((a, b) => a.z - b.z);
    ng.clearRect(0, 0, 90, 90); ng.lineWidth = 2; ng.font = 'bold 11px system-ui'; ng.textAlign = 'center'; ng.textBaseline = 'middle';
    for (const b of balls) {
      ng.strokeStyle = ng.fillStyle = b.color;
      if (b.label) { ng.beginPath(); ng.moveTo(45, 45); ng.lineTo(b.x, b.y); ng.stroke(); }
      ng.beginPath(); ng.arc(b.x, b.y, 9, 0, Math.PI * 2); ng.fill();
      if (b.label) { ng.fillStyle = '#111'; ng.fillText(b.label, b.x, b.y + 0.5); }
    }
  }
  let navDrag = null;
  nav.onpointerdown = e => { nav.setPointerCapture(e.pointerId); navDrag = { x: e.clientX, y: e.clientY, moved: 0 }; };
  nav.onpointermove = e => { if (!navDrag) return; const dx = e.clientX - navDrag.x, dy = e.clientY - navDrag.y; navDrag.x = e.clientX; navDrag.y = e.clientY; navDrag.moved += Math.abs(dx) + Math.abs(dy); if (navDrag.moved > 5) orbit(dx, dy); };
  nav.onpointerup = e => {
    if (navDrag && navDrag.moved <= 5) { const r = nav.getBoundingClientRect(), x = e.clientX - r.left, y = e.clientY - r.top, hit = [...balls].reverse().find(b => Math.hypot(b.x - x, b.y - y) < 13); if (hit) setView(hit.name); }
    navDrag = null;
  };

  // ---------- viewport pointer ----------
  const fingers = new Map();
  let drag = null, pinch = null;
  const two = () => { const [a, b] = [...fingers.values()]; return { d: Math.hypot(a.x - b.x, a.y - b.y), x: (a.x + b.x) / 2, y: (a.y + b.y) / 2 }; };
  function pickAt(x, y) {
    if (show.skeleton) {
      let best = null, near = 14;
      M.root.traverse(n => { if (!n.isBone) return; const [sx, sy] = screenOf(n.getWorldPosition(V())), d = Math.hypot(sx - x, sy - y); if (d < near) { near = d; best = n; } });
      if (best) return best;
    }
    const r = cv.getBoundingClientRect(), ray = new THREE.Raycaster();
    ray.setFromCamera(new THREE.Vector2((x - r.left) / r.width * 2 - 1, 1 - (y - r.top) / r.height * 2), cam);
    for (const m of meshes()) if (m.isSkinnedMesh) m.computeBoundingSphere(); // follows the current pose
    const shown = o => !o || (o.visible && shown(o.parent));
    return ray.intersectObjects(meshes().filter(shown), false)[0]?.object || null;
  }
  cv.addEventListener('pointerdown', e => {
    if (!active) return;
    pointer = [e.clientX, e.clientY];
    if (modal) { e.stopImmediatePropagation(); endModal(e.button !== 2); return; }
    if (gizmo.dragging || gizmo.axis) return;
    cv.setPointerCapture(e.pointerId); fingers.set(e.pointerId, { x: e.clientX, y: e.clientY });
    if (fingers.size === 2) { pinch = two(); drag = null; } else drag = { x: e.clientX, y: e.clientY, moved: 0, pan: e.shiftKey || e.button === 2 };
  });
  cv.addEventListener('pointermove', e => {
    if (!active) return;
    pointer = [e.clientX, e.clientY];
    if (modal) return applyModal();
    if (fingers.has(e.pointerId)) fingers.set(e.pointerId, { x: e.clientX, y: e.clientY });
    if (gizmo.dragging) return;
    if (fingers.size === 2) { const n = two(); if (pinch?.d && n.d) { zoom(pinch.d / n.d); pan(n.x - pinch.x, n.y - pinch.y); } pinch = n; return; }
    if (!drag) return;
    const dx = e.clientX - drag.x, dy = e.clientY - drag.y; drag.x = e.clientX; drag.y = e.clientY; drag.moved += Math.abs(dx) + Math.abs(dy);
    if (drag.moved > 5) drag.pan || e.shiftKey ? pan(dx, dy) : orbit(dx, dy);
  });
  const release = e => {
    if (!active) return;
    if (e.type === 'pointerup' && drag && drag.moved <= 5 && fingers.size === 1 && e.button === 0) select(pickAt(e.clientX, e.clientY));
    fingers.delete(e.pointerId); pinch = null; drag = null;
  };
  cv.addEventListener('pointerup', release); cv.addEventListener('pointercancel', release);
  cv.addEventListener('wheel', e => { if (!active) return; e.preventDefault(); zoom(Math.exp(e.deltaY * 0.001)); }, { passive: false });
  cv.addEventListener('contextmenu', e => { if (active) e.preventDefault(); });

  // ---------- timeline ----------
  const tl = $('timeline'), tg = tl.getContext('2d');
  const duration = () => M?.clips[time.clip]?.duration || 0;
  function apply() {
    const a = M.actions[time.clip];
    if (a) { a.time = time.t; M.mixer.update(0); }
  }
  function setTime(t) { time.t = THREE.MathUtils.clamp(t, 0, duration()); apply(); if (selected && (tab === 'object' || tab === 'data') && !time.playing) drawProperties(); }
  function setPlaying(on, dir = 1) {
    time.playing = on && duration() > 0; time.dir = dir;
    $('tPlay').textContent = time.playing && dir > 0 ? '❚❚' : '▶'; $('tBack').textContent = time.playing && dir < 0 ? '❚❚' : '◀';
    $('tPlay').setAttribute('aria-pressed', String(time.playing && dir > 0)); $('tBack').setAttribute('aria-pressed', String(time.playing && dir < 0));
  }
  function setClip(i, play = true) {
    M.mixer.stopAllAction(); time.clip = M.actions[i] ? i : -1;
    const a = M.actions[time.clip];
    a?.reset().setLoop(THREE.LoopRepeat).setEffectiveWeight(1).setEffectiveTimeScale(1).play();
    time.t = 0; time.start = 0; time.end = duration(); $('clip').value = time.clip;
    frameFields(); setTime(0); setPlaying(play); drawProperties();
  }
  function frameFields() { $('tStart').value = E.frameOf(time.start, time.fps); $('tEnd').value = E.frameOf(time.end, time.fps); }
  // keys of the selected node, or of the whole clip
  function keyList() {
    const clip = M?.clips[time.clip];
    if (!clip) return [];
    const own = selected ? clip.tracks.filter(t => { const n = THREE.PropertyBinding.parseTrackName(t.name).nodeName; return n === selected.name || n === selected.uuid; }) : [];
    return E.keyTimes(own.length ? own : clip.tracks);
  }
  function drawTimeline() {
    const w = tl.clientWidth, h = tl.clientHeight, k = Math.min(devicePixelRatio, 2);
    if (tl.width !== Math.round(w * k)) { tl.width = Math.round(w * k); tl.height = Math.round(h * k); }
    tg.setTransform(k, 0, 0, k, 0, 0); tg.clearRect(0, 0, w, h);
    const d = duration(), x = t => 14 + (d ? t / d : 0) * (w - 28);
    tg.fillStyle = '#3d3d3d'; tg.fillRect(x(time.start), 0, x(time.end) - x(time.start), h);
    const last = E.frameOf(d, time.fps), every = [1, 2, 5, 10, 20, 50, 100, 200, 500, 1000].find(s => s / Math.max(1, last) * (w - 28) > 34) || 1000;
    tg.font = '10px system-ui'; tg.textAlign = 'center'; tg.fillStyle = '#a0a0a0';
    for (let f = 0; f <= last; f += every) { const px = x(Math.min(d, f / time.fps)); tg.fillText(f, px, 10); tg.fillRect(px, 14, 1, h - 14); }
    tg.fillStyle = '#e8c35a';
    for (const t of keyList()) { const px = x(t); tg.beginPath(); tg.moveTo(px, h - 14); tg.lineTo(px + 3.5, h - 10); tg.lineTo(px, h - 6); tg.lineTo(px - 3.5, h - 10); tg.fill(); }
    const px = x(time.t); tg.fillStyle = '#4772b3'; tg.fillRect(px - 1, 0, 2, h); tg.fillRect(px - 16, 0, 32, 14); tg.fillStyle = '#fff'; tg.fillText(E.frameOf(time.t, time.fps), px, 10.5);
    $('tFrame').textContent = `${E.frameOf(time.t, time.fps)} / ${last}  ·  ${time.t.toFixed(2)} s`;
  }
  let scrubbing = false;
  const scrub = e => { const r = tl.getBoundingClientRect(); setPlaying(false); setTime(E.timeOf(E.frameOf(THREE.MathUtils.clamp((e.clientX - r.left - 14) / (r.width - 28), 0, 1) * duration(), time.fps), time.fps)); };
  tl.onpointerdown = e => { scrubbing = true; tl.setPointerCapture(e.pointerId); scrub(e); };
  tl.onpointermove = e => { if (scrubbing) scrub(e); };
  tl.onpointerup = tl.onpointercancel = () => { scrubbing = false; };

  const run = {
    play: () => setPlaying(!time.playing), 'frame:next': () => { setPlaying(false); setTime(E.stepFrame(time.t, 1, duration(), time.fps)); }, 'frame:prev': () => { setPlaying(false); setTime(E.stepFrame(time.t, -1, duration(), time.fps)); },
    'key:next': () => { setPlaying(false); setTime(E.nextKey(keyList(), time.t, 1)); }, 'key:prev': () => { setPlaying(false); setTime(E.nextKey(keyList(), time.t, -1)); },
    'frame:start': () => { setPlaying(false); setTime(time.start); }, 'frame:end': () => { setPlaying(false); setTime(time.end); },
    'view:front': () => setView('front'), 'view:back': () => setView('back'), 'view:right': () => setView('right'), 'view:left': () => setView('left'), 'view:top': () => setView('top'), 'view:bottom': () => setView('bottom'),
    ortho: () => { view.ortho = !view.ortho; }, frameAll: () => frame(M.root), frameSelected: () => frame(selected || M.root),
    'tool:translate': () => startModal('translate'), 'tool:rotate': () => startModal('rotate'), 'tool:scale': () => startModal('scale'), 'tool:select': () => setTool('select'),
    'reset:translate': () => resetTransform('p'), 'reset:rotate': () => resetTransform('q'), 'reset:scale': () => resetTransform('s'),
    undo: () => { if (history.undo()) drawProperties(); else say('Nothing to undo.'); }, redo: () => { if (history.redo()) drawProperties(); else say('Nothing to redo.'); },
    'shading:next': () => setShading(['wireframe', 'solid', 'material', 'rendered'][(['wireframe', 'solid', 'material', 'rendered'].indexOf(shading) + 1) % 4]),
    hide: () => { if (selected) { selected.visible = false; paintSelection(); drawOutliner(); drawProperties(); } }, showAll: () => { M.root.traverse(n => { n.visible = true; }); paintSelection(); drawOutliner(); drawProperties(); },
    deselect: () => select(null), sidebar: () => document.body.classList.toggle('no-side'), toolbar: () => document.body.classList.toggle('no-tools'),
  };
  function resetTransform(what) {
    const r = selected && rest.get(selected); if (!r) return;
    const before = snapshot(selected), to = snapshot(selected);
    for (const k of what === 'all' ? ['p', 'q', 's'] : [what]) to[k] = r[k];
    restore(selected, to); commit(selected, before);
  }
  addEventListener('keydown', e => {
    if (!active || !M) return;
    if (modal) {
      e.preventDefault();
      const axis = { KeyX: 'x', KeyY: 'y', KeyZ: 'z' }[e.code];
      if (e.code === 'Escape') return cancelModal();
      if (e.code === 'Enter' || e.code === 'NumpadEnter' || e.code === 'Space') return endModal(true);
      if (axis) modal.axis = modal.axis === axis ? null : axis;
      else if (e.code === 'KeyG' || e.code === 'KeyR' || e.code === 'KeyS') { const op = run['tool:' + { KeyG: 'translate', KeyR: 'rotate', KeyS: 'scale' }[e.code]]; cancelModal(); return op(); }
      else { const t = E.typed(modal.text, e.code); if (t === null) return; modal.text = t; }
      return applyModal();
    }
    if (e.target.closest?.('input,select,textarea') || (e.code === 'Space' && e.target.closest?.('button'))) return;
    const action = E.keyAction(e);
    if (action) { e.preventDefault(); run[action](); }
  });

  // ---------- header ----------
  function setShading(s) { shading = s; paint(); for (const b of $('shading').children) b.setAttribute('aria-pressed', b.dataset.shading === shading); }
  for (const b of $('shading').children) b.onclick = () => setShading(b.dataset.shading);
  for (const b of $('tools').children) b.onclick = () => setTool(b.dataset.tool);
  $('check').onchange = () => { check = $('check').value; paint(); };
  $('space').onchange = () => { space = $('space').value; syncGizmo(); };
  $('viewmenu').onchange = () => { const a = $('viewmenu').value; if (a) run[a](); $('viewmenu').value = ''; };
  for (const b of $('overlays').querySelectorAll('input')) b.onchange = () => { show[b.dataset.show] = b.checked; paint(); paintSelection(); };
  $('search').oninput = () => { search = $('search').value; drawOutliner(); };
  $('clip').onchange = () => setClip(+$('clip').value);
  $('tPlay').onclick = () => setPlaying(!(time.playing && time.dir > 0), 1);
  $('tBack').onclick = () => setPlaying(!(time.playing && time.dir < 0), -1);
  for (const [id, a] of [['tFirst', 'frame:start'], ['tPrevKey', 'key:prev'], ['tPrev', 'frame:prev'], ['tNext', 'frame:next'], ['tNextKey', 'key:next'], ['tLast', 'frame:end']]) $(id).onclick = () => run[a]();
  $('fps').onchange = () => { time.fps = +$('fps').value; frameFields(); drawProperties(); };
  const range = () => { const a = E.timeOf(Math.max(0, $('tStart').valueAsNumber || 0), time.fps), b = E.timeOf($('tEnd').valueAsNumber || 0, time.fps); time.start = Math.min(a, duration()); time.end = THREE.MathUtils.clamp(b, time.start, duration()); frameFields(); setTime(THREE.MathUtils.clamp(time.t, time.start, time.end)); };
  $('tStart').onchange = $('tEnd').onchange = range;

  return {
    render,
    unload() {
      if (!M) return;
      if (modal) cancelModal();
      drop(ghosts); drop(outlines); gizmo.detach(); selected = null;
      for (const m of meshes()) if (m.userData.original) m.material = m.userData.original;
      if (skeleton) { scene.remove(skeleton); skeleton.dispose(); skeleton = null; }
      M = null;
    },
    load(next, clipIndex) {
      M = next; history.clear(); rest.clear(); collapsed.clear(); search = $('search').value = '';
      M.root.traverse(n => { rest.set(n, snapshot(n)); if (n.isBone && n.parent?.isBone && n.parent.parent?.isBone) collapsed.add(n.uuid); });
      if (M.root.getObjectByProperty('isBone', true)) { skeleton = new THREE.SkeletonHelper(M.root); skeleton.visible = false; scene.add(skeleton); }
      $('clip').replaceChildren(...(M.clips.length ? M.clips.map((a, i) => new Option(`${a.name || 'clip ' + i} (${a.duration.toFixed(2)} s)`, i)) : [new Option('No clips', -1)]));
      view.target.set(0, M.height * 0.5, 0); view.dist = M.height * 2.6; view.yaw = 0.6; view.pitch = 0.2; view.ortho = false;
      if (active) { paint(); setClip(clipIndex); }
      time.wanted = clipIndex; select(null);
    },
    setActive(on) {
      if (modal) cancelModal();
      if (!on && M) { while (history.undo()); history.clear(); M.root.traverse(n => { n.visible = true; }); }
      active = on;
      fingers.clear(); drag = null;
      if (!M) return;
      extras.visible = !on; axes.visible = on && show.grid;
      paint(); paintSelection(); syncGizmo();
      if (on) { setClip(time.clip >= 0 && M.actions[time.clip] ? time.clip : time.wanted); drawOutliner(); drawProperties(); }
      else { if (skeleton) skeleton.visible = false; scene.environment = null; lamps.forEach(l => { l.visible = true; }); renderer.toneMapping = THREE.NoToneMapping; }
    },
    step(dt) {
      if (!active || !M) return;
      if (time.playing && !scrubbing) {
        const len = time.end - time.start;
        time.t = len > 0 ? time.start + THREE.MathUtils.euclideanModulo(time.t - time.start + dt * time.dir * +$('spd').value, len) : time.start;
        apply();
      }
      M.root.updateMatrixWorld(true);
      updateCamera();
      if (skeleton) skeleton.visible = show.skeleton;
      extras.grid.visible = show.grid; axes.visible = show.grid;
      if (boneMark.visible) selected.getWorldPosition(boneMark.position);
      dots.visible = show.verts && !!selected?.isMesh && selected.visible;
      if (dots.visible) {
        const n = Math.min(selected.geometry.attributes.position.count, 20000), a = new Float32Array(n * 3), p = V();
        for (let i = 0; i < n; i++) selected.getVertexPosition(i, p).applyMatrix4(selected.matrixWorld).toArray(a, i * 3);
        dots.geometry.setAttribute('position', new THREE.BufferAttribute(a, 3));
      }
      drawNav(); drawTimeline();
      $('overlay').textContent = E.viewName(view.yaw, view.pitch, view.ortho) + (selected ? `\n${nameOf(selected)}` : '');
      $('stats').hidden = !show.stats;
    },
    // for tests
    state: () => ({ selected: selected && nameOf(selected), tool, shading, check, time: { ...time }, view: { yaw: view.yaw, pitch: view.pitch, ortho: view.ortho, dist: view.dist }, modal: !!modal }),
    select: name => select(M.root.getObjectByName(name) || null), run: a => run[a](), object: () => selected,
  };
}
