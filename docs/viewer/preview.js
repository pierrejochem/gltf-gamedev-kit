// GLB/glTF game preview. Models are read locally with the File API; nothing is uploaded.
window.createImageBitmap = undefined; // textures via <img blob:>, which the page policy allows
const THREE = await import('three');
const { GLTFLoader } = await import('three/addons/loaders/GLTFLoader.js');
const { gaitWeights, cycleRate, approach, mapBones, strideInfo, directionWeights, jumpPose, jumpLegs, solveTwoBone, leanFor, spring, quadChains } = await import('./motion.js');
let meshopt = null;
try { meshopt = (await import('three/addons/libs/meshopt_decoder.module.js')).MeshoptDecoder; await meshopt.ready; } catch { meshopt = null; }

const $ = id => document.getElementById(id);
const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z);
const say = t => { $('msg').textContent = t; };

let renderer;
try { renderer = new THREE.WebGLRenderer({ antialias: true }); }
catch (e) { say('This device could not start WebGL, so no 3D preview is possible here.'); throw e; }
renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
$('view').prepend(renderer.domElement);
const scene = new THREE.Scene();
scene.background = new THREE.Color(0x232a34);
const camera = new THREE.PerspectiveCamera(60, 1, 0.05, 500);
scene.add(camera, new THREE.HemisphereLight(0xdde8ff, 0x40382c, 1.8));
const sun = new THREE.DirectionalLight(0xffffff, 2); sun.position.set(4, 8, 3); scene.add(sun);
const grid = new THREE.GridHelper(80, 80, 0x667084, 0x3b4452); scene.add(grid); // 1 m cells
for (const [x, z] of [[4, 4], [-5, 2], [3, -6], [-4, -5], [8, -1]]) {
  const b = new THREE.Mesh(new THREE.BoxGeometry(1, 1.8, 1), new THREE.MeshStandardMaterial({ color: 0x56657a }));
  b.position.set(x, 0.9, z); scene.add(b); // 1.8 m reference pillars
}
const weapon = new THREE.Group();
{
  const m = new THREE.MeshStandardMaterial({ color: 0x1b1e23, roughness: 0.5 });
  const part = (w, h, d, y, z) => { const p = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), m); p.position.set(0, y, z); weapon.add(p); };
  part(0.06, 0.08, 0.34, 0, 0); part(0.025, 0.025, 0.22, 0.015, -0.27); part(0.04, 0.12, 0.05, -0.09, 0.05);
  camera.add(weapon);
}

// ---------- test mannequin: joints are Groups, clips are built in code ----------
function mannequin() {
  const root = new THREE.Group(), clips = [];
  const skin = new THREE.MeshStandardMaterial({ color: 0xc9d2e0 }), dark = new THREE.MeshStandardMaterial({ color: 0xffb547 });
  const joint = (name, parent, x, y, z) => { const g = new THREE.Group(); g.name = name; g.position.set(x, y, z); parent.add(g); return g; };
  const limb = (p, len, r, mat = skin, dir = -1) => { const m = new THREE.Mesh(new THREE.CapsuleGeometry(r, Math.max(len - 2 * r, 0.01), 4, 12), mat); m.position.y = dir * len / 2; p.add(m); };
  const hips = joint('Hips', root, 0, 0.95, 0), spine = joint('Spine', hips, 0, 0.08, 0), chest = joint('Chest', spine, 0, 0.2, 0);
  const neck = joint('Neck', chest, 0, 0.28, 0), head = joint('Head', neck, 0, 0.08, 0);
  for (const [p, w, h, d] of [[spine, 0.22, 0.2, 0.14], [chest, 0.34, 0.28, 0.18]]) { const m = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), skin); m.position.y = h / 2; p.add(m); }
  const skull = new THREE.Mesh(new THREE.SphereGeometry(0.12, 20, 16), skin); skull.position.y = 0.11; head.add(skull);
  const nose = new THREE.Mesh(new THREE.BoxGeometry(0.16, 0.04, 0.04), dark); nose.position.set(0, 0.13, 0.11); head.add(nose);
  for (const [s, x] of [['L', 1], ['R', -1]]) {
    const th = joint('Thigh' + s, hips, 0.1 * x, 0, 0), sh = joint('Shin' + s, th, 0, -0.45, 0), ft = joint('Foot' + s, sh, 0, -0.45, 0);
    limb(th, 0.45, 0.08); limb(sh, 0.45, 0.06);
    const f = new THREE.Mesh(new THREE.BoxGeometry(0.11, 0.07, 0.24), dark); f.position.set(0, -0.015, 0.05); ft.add(f);
    const ua = joint('UpperArm' + s, chest, 0.21 * x, 0.23, 0), fa = joint('ForeArm' + s, ua, 0, -0.3, 0);
    limb(ua, 0.3, 0.055); limb(fa, 0.3, 0.045); joint('Hand' + s, fa, 0, -0.3, 0).add(new THREE.Mesh(new THREE.SphereGeometry(0.05), dark));
  }
  const TAU = Math.PI * 2, N = 24, e = new THREE.Euler(), q = new THREE.Quaternion();
  function clip(name, dur, pose) {
    const times = [], rot = {}, hipPos = [];
    for (let i = 0; i <= N; i++) {
      const p = i / N, f = pose(p); times.push(p * dur); hipPos.push(0, 0.95 + (f.y || 0), 0);
      for (const n in f.r) { q.setFromEuler(e.set(...f.r[n])); (rot[n] ||= []).push(q.x, q.y, q.z, q.w); }
    }
    const tracks = Object.entries(rot).map(([n, v]) => new THREE.QuaternionKeyframeTrack(n + '.quaternion', times, v));
    tracks.push(new THREE.VectorKeyframeTrack('Hips.position', times, hipPos));
    clips.push(new THREE.AnimationClip(name, dur, tracks));
  }
  // +x rotation swings a hanging limb backwards, so forward swing is negative
  const gait = (leg, knee, arm, bob, lean, elbow) => p => {
    const r = { Spine: [lean, 0.06 * Math.sin(TAU * p), 0], Chest: [0, -0.1 * Math.sin(TAU * p), 0] };
    for (const [s, o, x] of [['L', 0, 1], ['R', 0.5, -1]]) {
      const a = TAU * (p + o);
      r['Thigh' + s] = [-leg * Math.sin(a) - lean * 0.3, 0, 0];
      r['Shin' + s] = [0.08 + knee * Math.max(0, Math.cos(a)), 0, 0];
      r['Foot' + s] = [0.2 * Math.sin(a), 0, 0];
      r['UpperArm' + s] = [arm * Math.sin(a), 0, 0.09 * x];
      r['ForeArm' + s] = [-elbow, 0, 0];
    }
    return { r, y: bob * Math.cos(2 * TAU * p) - bob };
  };
  clip('Idle', 4, p => {
    const b = Math.sin(TAU * p), r = { Spine: [0.015 * b, 0, 0], Chest: [0.025 * b, 0, 0], Head: [-0.02 * b, 0.25 * Math.sin(TAU * p + 1), 0] };
    for (const [s, x] of [['L', 1], ['R', -1]]) { r['UpperArm' + s] = [0.03 * b, 0, 0.1 * x]; r['ForeArm' + s] = [-0.15, 0, 0]; r['Thigh' + s] = [0, 0, 0.02 * x]; r['Shin' + s] = [0.03, 0, 0]; r['Foot' + s] = [0, 0, 0]; }
    return { r, y: 0.006 * b };
  });
  clip('Walk', 1.1, gait(0.45, 0.9, 0.35, 0.025, 0.05, 0.25));
  clip('Run', 0.7, gait(0.85, 1.7, 0.9, 0.05, 0.25, 1.4));
  clip('Jump', 0.8, p => {
    const k = Math.sin(Math.PI * p), r = { Spine: [0.15 * k, 0, 0], Chest: [0, 0, 0] };
    for (const [s, x] of [['L', 1], ['R', -1]]) { r['Thigh' + s] = [-0.9 * k, 0, 0]; r['Shin' + s] = [1.5 * k, 0, 0]; r['Foot' + s] = [0.3 * k, 0, 0]; r['UpperArm' + s] = [-0.6 * k, 0, (0.1 + 0.6 * k) * x]; r['ForeArm' + s] = [-0.6 * k, 0, 0]; }
    return { r };
  });
  return { scene: root, animations: clips };
}

// ---------- model state ----------
const actor = new THREE.Group(), body = new THREE.Group(), facing = new THREE.Group(); actor.add(body); body.add(facing); scene.add(actor);
let model, clips = [], mixer, actions = [], current = null, helper = null, head = null, spineBones = [], rootBones = [], restore = [];
let height = 1.8, mode = 'play', cam = 'third', yaw = Math.PI, pitch = 0, orbitYaw = 0.6, orbitPitch = 0.15, orbitDist = 1;
let jumpT = null, long = false, legs = [], chains = [], tail = [], lean = [0, 0, 0, 0], wag = [0, 0, 0, 0], lastVel = [0, 0], lastYaw = 0, travelled = 0, sway = 0, swayV = 0;
const flags = { run: false, inplace: true, flip: false, gun: true, match: true, pause: false, bones: false, wire: false };
const map = { idle: -1, walk: -1, run: -1, jump: -1, back: -1, left: -1, right: -1 };
let bones = {}, gait = {}, vel = [0, 0], phase = 0, air = 0, airTime = 0, weights = gaitWeights(0, 1.5, 4.5);

function dispose(o) {
  o.traverse(n => {
    n.geometry?.dispose();
    for (const m of [n.material].flat().filter(Boolean)) { for (const v of Object.values(m)) v?.isTexture && v.dispose(); m.dispose(); }
  });
}
function show(gltf, label, notes = []) {
  if (model) { mixer.stopAllAction(); facing.remove(model); dispose(model); }
  if (helper) { scene.remove(helper); helper.dispose(); helper = null; }
  model = gltf.scene; clips = gltf.animations || []; facing.add(model);
  actor.position.set(0, 0, 0); actor.rotation.set(0, 0, 0); body.position.set(0, 0, 0); body.rotation.set(0, 0, 0); body.scale.set(1, 1, 1);
  actor.updateMatrixWorld(true); // parents too, or the new model is centred on where the old one stood
  const box = new THREE.Box3().setFromObject(model, true), size = box.getSize(V()), c = box.getCenter(V());
  if (!(size.y > 0)) { size.set(1, 1, 1); c.set(0, 0.5, 0); box.min.set(0, 0, 0); }
  height = size.y;
  const fit = height < 0.3 || height > 4 ? 1.8 / height : 1;
  const holder = new THREE.Group(); holder.scale.setScalar(fit); holder.position.set(-c.x * fit, -box.min.y * fit, -c.z * fit);
  facing.remove(model); holder.add(model); facing.add(holder); model = holder; height *= fit;

  let tris = 0, meshes = 0, joints = new Set(); const mats = new Set(), texs = new Set();
  head = null; spineBones = []; rootBones = []; restore = [];
  holder.traverse(n => {
    if (n.isMesh) {
      meshes++; n.frustumCulled = false;
      const g = n.geometry; tris += (g.index ? g.index.count : g.attributes.position.count) / 3 * (n.isInstancedMesh ? n.count : 1);
      for (const m of [n.material].flat()) { mats.add(m); for (const v of Object.values(m)) v?.isTexture && texs.add(v); }
      n.skeleton?.bones.forEach(b => joints.add(b));
    }
    if (!n.isMesh && n.name) {
      if (!head && /head/i.test(n.name) && !/top|end|front/i.test(n.name)) head = n;
      if (/spine|chest|neck|torso/i.test(n.name)) spineBones.push(n);
      if (/(^|[:_.\s])(root|hips?|pelvis)([_.\s]\d+)?$|hips$|pelvis$/i.test(n.name)) rootBones.push(n);
    }
  });
  mixer = new THREE.AnimationMixer(holder); actions = clips.map(a => mixer.clipAction(a)); current = null;
  if (joints.size) { helper = new THREE.SkeletonHelper(holder); helper.visible = flags.bones; scene.add(helper); }
  const find = res => { for (const re of res) { const i = clips.findIndex(a => re.test(a.name)); if (i >= 0) return i; } return -1; };
  map.idle = find([/idle/i, /stand|survey|breath/i]);
  map.walk = find([/walk.*(f|fwd|forward)([_\W]|$)/i, /walk/i]);
  map.run = find([/(run|sprint|jog).*(f|fwd|forward)([_\W]|$)/i, /run|sprint|jog/i]);
  map.jump = find([/jump/i]);
  if (map.jump >= 0 && clips[map.jump].duration < 0.4) map.jump = -1; // a fragment (wind-up, air pose), not a whole jump
  map.back = find([/(walk|run|jog).*(back|bwd|backward)/i, /back(ward)?.*(walk|run)/i]);
  map.left = find([/(walk|run|jog|strafe).*(left|_l\b)/i, /strafe.*l/i]);
  map.right = find([/(walk|run|jog|strafe).*(right|_r\b)/i, /strafe.*r/i]);
  const byName = new Map(); holder.traverse(n => { if (n.name && !n.isMesh && !byName.has(n.name)) byName.set(n.name, n); });
  const found = mapBones([...byName.keys()]);
  bones = Object.fromEntries(Object.entries(found).map(([k, v]) => [k, byName.get(v)]));
  const canGenerate = ['hips', 'thighL', 'shinL', 'footL', 'thighR', 'shinR', 'footR'].every(k => bones[k]);
  // a single clip with an unhelpful name is the walk if its feet move like one
  if (canGenerate && clips.length === 1 && Object.values(map).every(i => i < 0)) {
    map.walk = 0; measureGaits();
    if (!gait[0]) map.walk = -1;
  }
  if (canGenerate) {
    // fill the gaps in a humanoid: walk and run only when it has neither, idle and jump when missing
    // start from the standing pose of the idle clip: a file's stored pose can be anything
    if (map.idle >= 0) { mixer.stopAllAction(); actions[map.idle].reset().play(); mixer.update(0); actor.updateMatrixWorld(true); }
    const made = generateClips(bones), want = ['idle', 'walk', 'jump'];
    mixer.stopAllAction();
    if (map.walk < 0 && map.run < 0) want.push('run');
    const added = [];
    for (const [i, k] of ['idle', 'walk', 'run', 'jump'].entries()) {
      if (map[k] >= 0 || !want.includes(k)) continue;
      map[k] = clips.length; clips = clips.concat(made[i]); actions.push(mixer.clipAction(made[i])); added.push(k);
    }
    if (added.length) notes.push(`No ${added.join(', ')} clip, so the preview generated ${added.length > 1 ? 'them' : 'it'} from the bones. This tests the rig, not the final animation.`);
  } else if (clips.length && map.idle < 0 && map.walk < 0 && map.run < 0) map.walk = 0;
  measureGaits(); vel = [0, 0]; phase = 0; air = 0; jumpT = null; body.position.set(0, 0, 0); body.rotation.set(0, 0, 0); body.scale.set(1, 1, 1);
  long = size.y < Math.max(size.x, size.z);
  legs = long && map.jump < 0 ? jumpLegs([...byName.keys()]).map(([n, part]) => [byName.get(n), part]) : [];
  // legs to plant while crouching, and tail bones to swing
  const names = [...byName.keys()];
  const named = long ? quadChains(names) : ['L', 'R'].map(s => [found['thigh' + s], found['shin' + s], found['foot' + s]]).filter(c => c.every(Boolean));
  chains = named.map(c => c.map(n => byName.get(n)));
  tail = names.filter(n => /tail/i.test(n)).map(n => byName.get(n));
  lean = [0, 0, 0, 0]; wag = [0, 0, 0, 0]; lastVel = [0, 0]; lastYaw = 0;
  buildUI();
  $('name').textContent = label;
  const info = [['Triangles', Math.round(tris).toLocaleString()], ['Meshes (draw calls, about)', meshes], ['Materials / textures', `${mats.size} / ${texs.size}`], ['Bones', joints.size], ['Clips', clips.length], ['Size W×H×D', `${size.x.toFixed(2)} × ${size.y.toFixed(2)} × ${size.z.toFixed(2)} m`]];
  if (fit !== 1) notes.push(`The file is ${size.y.toFixed(2)} m tall, so it is shown scaled to 1.8 m. Fix the export scale (glTF units are metres).`);
  if (!clips.length) notes.push('No animation clips: it will move without animating.');
  $('info').replaceChildren(...info.map(([k, v]) => { const tr = document.createElement('tr'); for (const t of [k, v]) { const td = document.createElement('td'); td.textContent = t; tr.append(td); } return tr; }));
  say(notes.join(' '));
  applyFlags(); orbitDist = size.y >= Math.max(size.x, size.z) ? 0.68 : 1; if (mode === 'inspect') playClip(0);
}

// Procedural clips for any humanoid rig: each joint is turned about the character's side axis,
// relative to its rest pose, so bone axes and naming conventions do not matter.
function generateClips(rig) {
  model.updateMatrixWorld(true);
  const rootQ = actor.getWorldQuaternion(new THREE.Quaternion()).invert();
  const restWorld = o => rootQ.clone().multiply(o.getWorldQuaternion(new THREE.Quaternion()));
  const info = {};
  for (const [key, bone] of Object.entries(rig)) info[key] = { bone, rest: bone.quaternion.clone(), parent: restWorld(bone.parent) };
  // the character's own side and front, taken from its hips, so a model facing -Z works too
  const X = actor.worldToLocal(rig.thighL.getWorldPosition(V())).sub(actor.worldToLocal(rig.thighR.getWorldPosition(V()))).setY(0).normalize();
  const Z = X.clone().cross(V(0, 1, 0)), turn = new THREE.Quaternion(), delta = new THREE.Quaternion();
  // arms of a T- or A-pose are first lowered to the sides
  const lower = {};
  for (const [s, child] of [['L', rig.foreArmL], ['R', rig.foreArmR]]) {
    const arm = rig['upperArm' + s];
    if (!arm || !child) continue;
    const from = actor.worldToLocal(arm.getWorldPosition(V())), dir = actor.worldToLocal(child.getWorldPosition(V())).sub(from).normalize();
    const to = V(Math.sign(dir.x || 1) * 0.12, -1, 0).normalize();
    lower['upperArm' + s] = new THREE.Quaternion().setFromUnitVectors(dir, to);
  }
  const hips = rig.hips, hipRest = hips.position.clone();
  const up = V(0, 1, 0).applyQuaternion(hips.parent.getWorldQuaternion(new THREE.Quaternion()).invert());
  up.divideScalar(hips.parent.getWorldScale(V()).y || 1);
  // every bone the cycle does not swing is held in the same pose, or it would snap back to the stored one
  // tracks are addressed by name, like the file's own: by uuid the mixer would treat them as a second
  // property and the two would overwrite each other instead of blending
  const at = o => o.name || o.uuid;
  const held = [], swung = new Set(Object.values(rig));
  model.traverse(o => {
    if (!o.isBone) return;
    if (!swung.has(o)) held.push(new THREE.QuaternionKeyframeTrack(at(o) + '.quaternion', [0], o.quaternion.toArray()));
    if (o !== hips) held.push(new THREE.VectorKeyframeTrack(at(o) + '.position', [0], o.position.toArray()));
  });
  const make = (name, duration, pose) => {
    const N = 32, times = [], rot = {}, lift = [];
    for (let i = 0; i <= N; i++) {
      const p = i / N, f = pose(p); times.push(p * duration);
      lift.push(...hipRest.clone().addScaledVector(up, (f.y || 0) * height).toArray());
      for (const [key, d] of Object.entries(info)) {
        const [pitchX = 0, rollZ = 0] = f.r[key] || [];
        delta.setFromAxisAngle(X, pitchX);
        if (rollZ) delta.premultiply(turn.setFromAxisAngle(Z, rollZ));
        if (lower[key]) delta.multiply(lower[key]);
        const local = d.parent.clone().invert().multiply(delta).multiply(d.parent).multiply(d.rest);
        (rot[key] ||= []).push(local.x, local.y, local.z, local.w);
      }
    }
    const tracks = Object.entries(rot).map(([key, v]) => new THREE.QuaternionKeyframeTrack(at(info[key].bone) + '.quaternion', times, v));
    tracks.push(new THREE.VectorKeyframeTrack(at(hips) + '.position', times, lift));
    tracks.push(...held);
    return new THREE.AnimationClip(name, duration, tracks);
  };
  const TAU = Math.PI * 2;
  // +x rotation swings a hanging limb backwards, so forward swing is negative
  const cycle = (leg, knee, arm, bob, lean, elbow) => p => {
    const r = { spine: [lean, 0] };
    for (const [s, o] of [['L', 0], ['R', 0.5]]) {
      const a = TAU * (p + o), thigh = -leg * Math.sin(a) - lean * 0.3, shin = 0.08 + knee * Math.max(0, Math.cos(a));
      r['thigh' + s] = [thigh, 0]; r['shin' + s] = [shin, 0]; r['foot' + s] = [0.2 * Math.sin(a) - shin * 0.3, 0];
      r['upperArm' + s] = [arm * Math.sin(a), 0]; r['foreArm' + s] = [-elbow, 0];
    }
    return { r, y: bob * Math.cos(2 * TAU * p) - bob };
  };
  return [
    make('Generated idle', 4, p => ({ r: { spine: [0.015 * Math.sin(TAU * p), 0], chest: [0.02 * Math.sin(TAU * p), 0], head: [-0.015 * Math.sin(TAU * p), 0], foreArmL: [-0.12, 0], foreArmR: [-0.12, 0] }, y: 0.003 * Math.sin(TAU * p) })),
    make('Generated walk', 1.1, cycle(0.45, 0.9, 0.35, 0.014, 0.05, 0.25)),
    make('Generated run', 0.7, cycle(0.85, 1.7, 0.9, 0.028, 0.22, 1.4)),
    make('Generated jump', 0.8, p => {
      const k = Math.sin(Math.PI * p), r = { spine: [0.15 * k, 0] };
      for (const s of ['L', 'R']) { r['thigh' + s] = [-0.9 * k, 0]; r['shin' + s] = [1.5 * k, 0]; r['foot' + s] = [-0.3 * k, 0]; r['upperArm' + s] = [-0.6 * k, 0]; r['foreArm' + s] = [-0.6 * k, 0]; }
      return { r };
    }),
  ];
}

// Sample walk and run once to learn how fast their feet move and when the left foot plants.
function measureGaits() {
  gait = {};
  if (!bones.footL || !bones.footR) return;
  for (const i of [map.walk, map.run, map.back, map.left, map.right]) {
    const a = actions[i];
    if (!a || gait[i] !== undefined) continue;
    mixer.stopAllAction(); a.reset().play();
    const duration = a.getClip().duration, feet = [[], []];
    for (let n = 0; n < 48; n++) {
      a.time = duration * n / 48; mixer.update(0); actor.updateMatrixWorld(true);
      [bones.footL, bones.footR].forEach((f, side) => { const w = actor.worldToLocal(f.getWorldPosition(V()));
        // forward position relative to the hips, so clips with root motion measure the same
        feet[side].push({ y: w.y, z: w.z - (bones.hips ? actor.worldToLocal(bones.hips.getWorldPosition(V())).z : 0) }); });
    }
    gait[i] = strideInfo(feet[0], feet[1], duration);
  }
  mixer.stopAllAction();
}

// Blend idle, walk and run by speed, with both gaits on one shared phase.
function locomotion(speed, dirX, dirZ, dt) {
  const walkV = +$('vw').value, runV = +$('vr').value;
  weights = gaitWeights(speed, walkV, runV);
  let walkI = map.walk >= 0 ? map.walk : map.run, runI = map.run >= 0 ? map.run : walkI, reverse = 1;
  // facing away from the movement (aim locked): use strafe and back clips, or play the walk backwards
  const dirs = directionWeights(dirX, dirZ), side = dirs.left > dirs.right ? 'left' : 'right';
  if (dirs.back > 0.5) { if (map.back >= 0) walkI = runI = map.back; else reverse = -1; }
  else if (dirs[side] > 0.5 && map[side] >= 0) walkI = runI = map[side];
  const strideOf = (i, fallback) => (gait[i]?.stride) || fallback;
  const walkStride = strideOf(walkI, walkV * (actions[walkI]?.getClip().duration || 1));
  const runStride = strideOf(runI, runV * (actions[runI]?.getClip().duration || 0.7));
  let rate = cycleRate(speed, weights, walkStride, runStride);
  if (!flags.match && rate) rate = weights.run > 0.5 ? 1 / actions[runI].getClip().duration : 1 / actions[walkI].getClip().duration;
  if (jumpT !== null && jumpPose(jumpT)?.airborne) rate = 0; // no running in mid-air
  phase = THREE.MathUtils.euclideanModulo(phase + reverse * rate * dt, 1);
  air += ((actor.position.y > 0 ? 1 : 0) - air) * (1 - Math.exp(-20 * dt));
  const want = new Map(), add = (i, w) => { if (actions[i] && w > 0.001) want.set(i, (want.get(i) || 0) + w); };
  const ground = map.jump >= 0 ? 1 - air : 1;
  add(map.idle, weights.idle * ground); add(walkI, weights.walk * ground); add(runI, weights.run * ground);
  if (map.jump >= 0) add(map.jump, air);
  actions.forEach((a, i) => {
    const w = want.get(i);
    if (!w) { if (a.isScheduled()) a.stop(); return; }
    if (!a.isScheduled()) a.reset().setLoop(THREE.LoopRepeat).play();
    a.setEffectiveWeight(w);
    if (i === map.idle) a.timeScale = 1;
    else {
      a.timeScale = 0; // driven by the shared phase
      const d = a.getClip().duration;
      a.time = i === map.jump ? Math.min(airTime / 0.86, 0.99) * d : ((phase + (gait[i]?.start || 0)) % 1) * d;
    }
  });
}

function playClip(i) { mixer.stopAllAction(); current = actions[i] || null; current?.reset().setLoop(THREE.LoopRepeat).setEffectiveWeight(1).setEffectiveTimeScale(1).play(); $('clip').value = current ? i : -1; if (!current) { $('scrub').value = 0; $('ot').textContent = ''; } }

// ---------- UI ----------
const press = (id, on) => $(id).setAttribute('aria-pressed', String(on));
function buildUI() {
  $('clip').replaceChildren(...(clips.length ? clips.map((a, i) => new Option(`${a.name || 'clip ' + i} (${a.duration.toFixed(2)} s)`, i)) : [new Option('No clips', -1)]));
  $('map').replaceChildren(...Object.keys(map).map(k => {
    const l = document.createElement('label'), s = document.createElement('select');
    s.append(new Option('none', -1), ...clips.map((a, i) => new Option(a.name || 'clip ' + i, i))); s.value = map[k];
    s.onchange = () => { map[k] = +s.value; measureGaits(); };
    l.append(k[0].toUpperCase() + k.slice(1), s); return l;
  }));
}
for (const [id, label] of [['third', 'Third person'], ['shoulder', 'Over shoulder'], ['first', 'First person'], ['front', 'Front'], ['top', 'Top down']]) {
  const b = document.createElement('button'); b.textContent = label; b.id = 'c_' + id; b.setAttribute('aria-pressed', id === cam);
  b.onclick = () => { cam = id; [...$('cams').children].forEach(x => x.setAttribute('aria-pressed', x === b)); };
  $('cams').append(b);
}
function applyFlags() {
  facing.rotation.y = flags.flip ? Math.PI : 0;
  if (helper) helper.visible = flags.bones;
  model.traverse(n => { if (n.isMesh) for (const m of [n.material].flat()) m.wireframe = flags.wire; });
}
for (const k of Object.keys(flags)) $(k).onclick = () => { flags[k] = !flags[k]; press(k, flags[k]); applyFlags(); if (k === 'flip') measureGaits(); };
function setMode(m) {
  mode = m; press('mPlay', m === 'play'); press('mInspect', m === 'inspect');
  $('play').hidden = m !== 'play'; $('inspect').hidden = m !== 'inspect'; $('stick').hidden = $('acts').hidden = m !== 'play';
  mixer.stopAllAction(); current = null;
  if (m === 'inspect') { jumpT = null; body.position.set(0, 0, 0); body.rotation.set(0, 0, 0); body.scale.set(1, 1, 1); actor.position.set(0, 0, 0); actor.rotation.y = 0; playClip(Math.max(0, +$('clip').value)); }
}
$('mPlay').onclick = () => setMode('play'); $('mInspect').onclick = () => setMode('inspect');
$('clip').onchange = () => playClip(+$('clip').value);
$('scrub').oninput = () => { if (!current) return; flags.pause = true; press('pause', true); current.time = +$('scrub').value * current.getClip().duration; };
const speeds = () => { $('ow').textContent = (+$('vw').value).toFixed(1); $('or').textContent = (+$('vr').value).toFixed(1); $('ospd').textContent = (+$('spd').value).toFixed(2) + '×'; };
for (const id of ['vw', 'vr', 'spd']) $(id).oninput = speeds; speeds();

// ---------- input ----------
const keys = new Set(), stick = { x: 0, y: 0 };
addEventListener('keydown', e => { if (e.target.closest?.('select,input')) return; keys.add(e.code); if (e.code === 'Space') { e.preventDefault(); jump(); } });
addEventListener('keyup', e => keys.delete(e.code));
addEventListener('blur', () => keys.clear());
function jump() { if (mode === 'play' && jumpT === null) { jumpT = 0; airTime = 0; } }
$('jump').onclick = jump;
let stickId = null;
const moveStick = e => { const r = $('stick').getBoundingClientRect(); let x = (e.clientX - r.left - 56) / 44, y = (e.clientY - r.top - 56) / 44; const l = Math.hypot(x, y); if (l > 1) { x /= l; y /= l; } stick.x = x; stick.y = y; $('knob').style.transform = `translate(${x * 34}px,${y * 34}px)`; };
$('stick').onpointerdown = e => { stickId = e.pointerId; $('stick').setPointerCapture(stickId); moveStick(e); };
$('stick').onpointermove = e => { if (e.pointerId === stickId) moveStick(e); };
$('stick').onpointerup = $('stick').onpointercancel = () => { stickId = null; stick.x = stick.y = 0; $('knob').style.transform = ''; };
let look = null;
const cv = renderer.domElement, fingers = new Map();
let pinch = 0;
const spread = () => { const [a, b] = [...fingers.values()]; return Math.hypot(a.x - b.x, a.y - b.y); };
cv.onpointerdown = e => {
  cv.setPointerCapture(e.pointerId); fingers.set(e.pointerId, { x: e.clientX, y: e.clientY });
  if (fingers.size === 2) { pinch = spread(); look = null; } else look = { id: e.pointerId, x: e.clientX, y: e.clientY };
};
cv.onpointermove = e => {
  if (fingers.has(e.pointerId)) fingers.set(e.pointerId, { x: e.clientX, y: e.clientY });
  if (fingers.size === 2) { // two fingers on the view: zoom
    const d = spread(); if (pinch && d) orbitDist = THREE.MathUtils.clamp(orbitDist * pinch / d, 0.45, 4); pinch = d; return;
  }
  if (!look || e.pointerId !== look.id) return;
  const dx = e.clientX - look.x, dy = e.clientY - look.y; look.x = e.clientX; look.y = e.clientY;
  if (mode === 'play') { yaw -= dx * 0.006; pitch = THREE.MathUtils.clamp(pitch - dy * 0.005, -1.2, 1.2); swayV += dx * 0.0008; }
  else { orbitYaw -= dx * 0.008; orbitPitch = THREE.MathUtils.clamp(orbitPitch + dy * 0.006, -1.3, 1.4); }
};
cv.onpointerup = cv.onpointercancel = e => { fingers.delete(e.pointerId); pinch = 0; look = null; };
cv.addEventListener('wheel', e => { e.preventDefault(); orbitDist = THREE.MathUtils.clamp(orbitDist * Math.exp(e.deltaY * 0.001), 0.3, 4); }, { passive: false });

// ---------- loading ----------
function parseGLB(buf) {
  const d = new DataView(buf);
  if (buf.byteLength < 20 || d.getUint32(0, true) !== 0x46546C67) throw new Error('This is not a GLB file.');
  if (d.getUint32(4, true) !== 2) throw new Error(`GLB version ${d.getUint32(4, true)} is not supported.`);
  const n = d.getUint32(12, true); if (20 + n > buf.byteLength) throw new Error('The file is truncated.');
  return JSON.parse(new TextDecoder().decode(new Uint8Array(buf, 20, n)));
}
// .gltf plus side files -> one GLB in memory, so the loader never has to fetch
async function packGLTF(main, files) {
  const json = JSON.parse(await main.text()), parts = []; let size = 0;
  const bytes = async uri => {
    if (uri.startsWith('data:')) { const b = atob(uri.slice(uri.indexOf(',') + 1)); return Uint8Array.from(b, c => c.charCodeAt(0)); }
    const want = decodeURIComponent(uri).split('/').pop(), f = files.find(x => x.name === want);
    if (!f) throw new Error(`Also select the file "${want}" together with the .gltf.`);
    return new Uint8Array(await f.arrayBuffer());
  };
  const push = b => { const at = size; parts.push([at, b]); size += b.length + (4 - b.length % 4) % 4; return at; };
  const base = [];
  for (const b of json.buffers || []) base.push(push(await bytes(b.uri)));
  for (const v of json.bufferViews || []) {
    v.byteOffset = (v.byteOffset || 0) + base[v.buffer]; v.buffer = 0;
    for (const x of ['EXT_meshopt_compression', 'KHR_meshopt_compression']) { const m = v.extensions?.[x]; if (m) { m.byteOffset = (m.byteOffset || 0) + base[m.buffer]; m.buffer = 0; } }
  }
  for (const im of json.images || []) {
    if (im.uri === undefined) continue;
    const b = await bytes(im.uri);
    im.mimeType ||= b[0] === 0x89 ? 'image/png' : 'image/jpeg';
    (json.bufferViews ||= []).push({ buffer: 0, byteOffset: push(b), byteLength: b.length }); im.bufferView = json.bufferViews.length - 1; delete im.uri;
  }
  json.buffers = size ? [{ byteLength: size }] : undefined;
  let text = new TextEncoder().encode(JSON.stringify(json)); const pad = (4 - text.length % 4) % 4;
  const out = new Uint8Array(28 + text.length + pad + size), d = new DataView(out.buffer);
  [0x46546C67, 2, out.length, text.length + pad, 0x4E4F534A].forEach((v, i) => d.setUint32(i * 4, v, true));
  out.set(text, 20); out.fill(32, 20 + text.length, 20 + text.length + pad);
  const p = 20 + text.length + pad; d.setUint32(p, size, true); d.setUint32(p + 4, 0x004E4942, true);
  for (const [at, b] of parts) out.set(b, p + 8 + at);
  return out.buffer;
}
async function load(files) {
  const main = files.find(f => /\.(glb|gltf)$/i.test(f.name));
  if (!main) return say('Choose a .glb or .gltf file.');
  say('Loading ' + main.name + '…');
  try {
    const buf = /\.glb$/i.test(main.name) ? await main.arrayBuffer() : await packGLTF(main, files);
    const req = parseGLB(buf).extensionsRequired || [];
    const blocked = req.filter(x => /draco|basisu/i.test(x) || (/meshopt/i.test(x) && !meshopt));
    if (blocked.length) return say(`This preview cannot decode ${blocked.join(', ')}. Export without it and try again.`);
    const loader = new GLTFLoader(); if (meshopt) loader.setMeshoptDecoder(meshopt);
    show(await loader.parseAsync(buf, ''), main.name);
  } catch (e) { say('Could not load: ' + e.message); }
}
$('open').onclick = () => $('file').click();
$('file').onchange = () => { load([...$('file').files]); $('file').value = ''; };
addEventListener('dragover', e => e.preventDefault());
addEventListener('drop', e => { e.preventDefault(); load([...e.dataTransfer.files]); });

// ---------- frame ----------
const R = new THREE.Quaternion(), P = new THREE.Quaternion(), axis = V();
// rotate a bone by an angle about a world axis
function turnBone(b, about, angle) { turnBy(b, R.setFromAxisAngle(about, angle)); }
function turnBy(b, q) {
  b.parent.getWorldQuaternion(P);
  b.quaternion.premultiply(P).premultiply(q).premultiply(P.invert()); b.updateMatrixWorld(true);
}
// the body has sunk by `sink`: put each foot back that much higher relative to it, with two-bone IK
function plantFeet(list, sink, keep) {
  const at = o => o.getWorldPosition(V()), swing = new THREE.Quaternion();
  for (const [upper, lower, end] of list) {
    for (const b of [upper, lower, end]) keep(b);
    const a = at(upper), target = at(end).add(V(0, sink, 0)), endQ = end.getWorldQuaternion(new THREE.Quaternion());
    const s = solveTwoBone(a.toArray(), at(lower).toArray(), at(end).toArray(), target.toArray());
    const knee = V().fromArray(s.knee);
    turnBy(upper, swing.setFromUnitVectors(at(lower).sub(a).normalize(), knee.clone().sub(a).normalize()));
    turnBy(lower, swing.setFromUnitVectors(at(end).sub(at(lower)).normalize(), V().fromArray(s.end).sub(at(lower)).normalize()));
    end.quaternion.copy(end.parent.getWorldQuaternion(new THREE.Quaternion()).invert().multiply(endQ)); end.updateMatrixWorld(true);
  }
}
const clock = new THREE.Timer();
function step(dt) {
  for (const [o, p, q, s] of restore) { o.position.copy(p); o.quaternion.copy(q); o.scale.copy(s); }
  restore = [];
  const keep = o => restore.push([o, o.position.clone(), o.quaternion.clone(), o.scale.clone()]);
  let moving = 0, speed = 0;
  if (mode === 'play') {
    let x = stick.x + (keys.has('KeyD') ? 1 : 0) - (keys.has('KeyA') ? 1 : 0);
    let z = -stick.y + (keys.has('KeyW') ? 1 : 0) - (keys.has('KeyS') ? 1 : 0);
    const l = Math.hypot(x, z); if (l > 1) { x /= l; z /= l; } moving = Math.min(l, 1);
    const running = flags.run || keys.has('ShiftLeft') || keys.has('ShiftRight');
    const top = (running ? +$('vr').value : +$('vw').value) * moving;
    const fwd = V(Math.sin(yaw), 0, Math.cos(yaw)), right = V(-fwd.z, 0, fwd.x);
    const dir = fwd.clone().multiplyScalar(z).addScaledVector(right, x);
    if (moving > 0.05) dir.normalize();
    // speed builds up and dies down instead of switching
    vel = approach(vel, moving > 0.05 ? [dir.x * top, dir.z * top] : [0, 0], moving > 0.05 ? 12 : 16, dt);
    speed = Math.hypot(vel[0], vel[1]);
    actor.position.x += vel[0] * dt; actor.position.z += vel[1] * dt;
    travelled += speed * dt;
    const aimLocked = cam === 'first' || cam === 'shoulder';
    const goal = aimLocked || moving <= 0.05 ? (aimLocked ? yaw : actor.rotation.y) : Math.atan2(dir.x, dir.z);
    const d = THREE.MathUtils.euclideanModulo(goal - actor.rotation.y + Math.PI, Math.PI * 2) - Math.PI;
    actor.rotation.y += d * (1 - Math.exp(-14 * dt));
    if (jumpT !== null) jumpT += dt;
    const hop = jumpT === null ? null : jumpPose(jumpT);
    if (!hop) jumpT = null;
    actor.position.y = hop ? hop.lift : 0;
    // tilt about the middle of the body, and squash when pushing off and landing
    // acceleration seen by the character, for leaning into starts, stops and turns
    const h = actor.rotation.y, ax = dt > 0 ? (vel[0] - lastVel[0]) / dt : 0, az = dt > 0 ? (vel[1] - lastVel[1]) / dt : 0;
    lastVel = [...vel];
    const goalLean = leanFor(-(ax * Math.cos(h) - az * Math.sin(h)), ax * Math.sin(h) + az * Math.cos(h));
    [lean[0], lean[1]] = spring(lean[0], lean[1], goalLean.pitch * (long ? 0.4 : 1), 2.2, 1, dt);
    [lean[2], lean[3]] = spring(lean[2], lean[3], goalLean.roll, 2.2, 1, dt);
    // tilt about the middle of the body
    const tilt = -(hop?.pitch || 0) * (long ? 0.35 : 0.08), mid = height * 0.5;
    body.rotation.set(tilt + lean[0] * 0.5, 0, lean[2] * 0.5);
    body.position.set(0, mid * (1 - Math.cos(tilt)) - (chains.length ? (hop?.squash || 0) * height * 0.11 : 0), -mid * Math.sin(tilt));
    body.scale.y = chains.length ? 1 : 1 - (hop?.squash || 0) * 0.14; // no legs to bend: squash instead
    // the tail lags behind turns and height changes, then overshoots
    const turn = dt > 0 ? THREE.MathUtils.euclideanModulo(h - lastYaw + Math.PI, Math.PI * 2) - Math.PI : 0;
    lastYaw = h;
    [wag[0], wag[1]] = spring(wag[0], wag[1], THREE.MathUtils.clamp(-(dt > 0 ? turn / dt : 0) * 0.18, -0.9, 0.9), 1.6, 0.3, dt);
    [wag[2], wag[3]] = spring(wag[2], wag[3], (hop?.pitch || 0) * 0.5 + (hop?.squash || 0) * -0.25, 1.8, 0.35, dt);
    if (actor.position.y > 0) airTime += dt;
    // movement direction as the character sees it
    const facingY = actor.rotation.y, vx = speed ? vel[0] / speed : 0, vz = speed ? vel[1] / speed : 1;
    locomotion(speed, -(vx * Math.cos(facingY) - vz * Math.sin(facingY)), vx * Math.sin(facingY) + vz * Math.cos(facingY), dt);
    $('motion').textContent = `${speed.toFixed(1)} m/s. Idle ${Math.round(weights.idle * 100)}%, walk ${Math.round(weights.walk * 100)}%, run ${Math.round(weights.run * 100)}%.` +
      (gait[map.walk] ? ` Walk clip made for ${gait[map.walk].speed.toFixed(1)} m/s.` : '');
    mixer.update(dt);
  } else mixer.update(flags.pause ? 0 : dt * +$('spd').value);

  if (mode === 'play' && flags.inplace && clips.length) for (const b of rootBones) {
    keep(b);
    model.updateMatrixWorld(true);
    // cancel horizontal drift of the root or hips relative to the actor
    const w = actor.worldToLocal(b.getWorldPosition(V()));
    const h = (b.userData.home ||= w.clone());
    w.x = h.x; w.z = h.z; b.position.copy(b.parent.worldToLocal(actor.localToWorld(w)));
  }
  actor.updateMatrixWorld(true);
  const hop = mode === 'play' && jumpT !== null ? jumpPose(jumpT) : null;
  if (mode === 'play' && tail.length) for (const b of tail) {
    keep(b);
    turnBone(b, axis.set(0, 1, 0), wag[0] / tail.length);
    turnBone(b, axis.set(1, 0, 0).applyQuaternion(actor.quaternion), wag[2] / tail.length);
  }
  // crouching: the body sinks and the legs bend so the feet stay where they were
  if (hop?.squash && chains.length) plantFeet(chains, hop.squash * height * 0.11, keep);
  if (hop && legs.length) {
    axis.set(1, 0, 0).applyQuaternion(actor.quaternion); // +angle swings a hanging limb backwards
    const push = Math.max(0, hop.reach), drop = Math.max(0, -hop.reach);
    const swing = { frontUpper: -0.7 * hop.tuck - 0.3 * drop, frontLower: 1.3 * hop.tuck * (1 - drop), hindUpper: 0.8 * push - 0.6 * drop, hindLower: 0.3 * push + 0.8 * drop };
    for (const [b, part] of legs) {
      keep(b);
      turnBone(b, axis, swing[part]);
    }
  }
  // aim offset: spread camera pitch over the spine, about the character's right axis
  if (mode === 'play' && spineBones.length) {
    axis.set(1, 0, 0).applyQuaternion(actor.quaternion);
    for (const b of spineBones) {
      keep(b);
      R.setFromAxisAngle(axis, -pitch * 0.7 / spineBones.length); b.parent.getWorldQuaternion(P);
      b.quaternion.premultiply(P).premultiply(R).premultiply(P.invert()); b.updateMatrixWorld(true);
    }
  }
  if (mode === 'play' && cam === 'first' && head) { keep(head); head.scale.setScalar(0.001); }
  actor.updateMatrixWorld(true);

  // camera
  const p = actor.position, h = height;
  if (mode === 'inspect') {
    const d = h * 2.2 * orbitDist, t = V(0, h * 0.5, 0);
    camera.position.set(Math.sin(orbitYaw) * Math.cos(orbitPitch) * d, h * 0.5 + Math.sin(orbitPitch) * d, Math.cos(orbitYaw) * Math.cos(orbitPitch) * d); camera.lookAt(t);
  } else {
    const aim = V(Math.sin(yaw) * Math.cos(pitch), Math.sin(pitch), Math.cos(yaw) * Math.cos(pitch));
    const right = V(-Math.cos(yaw), 0, Math.sin(yaw)), eye = V(p.x, p.y + h * 0.9, p.z);
    if (cam === 'first') {
      const e = head ? head.getWorldPosition(V()).add(V(0, h * 0.04, 0)) : eye;
      camera.position.copy(e).addScaledVector(V(Math.sin(yaw), 0, Math.cos(yaw)), h * 0.07); camera.lookAt(camera.position.clone().add(aim));
    } else if (cam === 'front') { camera.position.copy(eye).add(V(Math.sin(yaw) * h * 2, 0, Math.cos(yaw) * h * 2)); camera.lookAt(p.x, p.y + h * 0.6, p.z); }
    else if (cam === 'top') { camera.position.set(p.x - Math.sin(yaw) * h, p.y + h * 5, p.z - Math.cos(yaw) * h); camera.lookAt(p.x, p.y, p.z); }
    else {
      const near = cam === 'shoulder';
      camera.position.copy(eye).addScaledVector(aim, -h * (near ? 0.9 : 2.2) * orbitDist).addScaledVector(right, near ? h * 0.3 : 0);
      camera.position.y = Math.max(0.1, camera.position.y + h * (near ? 0.05 : 0.15));
      const drop = near ? 0 : h * 4.5 * Math.max(0, 1 - orbitDist);
      camera.lookAt(eye.clone().addScaledVector(aim, h * 4).addScaledVector(right, near ? h * 0.3 : 0).add(V(0, -drop, 0)));
    }
  }
  const fps = mode === 'play' && cam === 'first';
  weapon.visible = fps && flags.gun; $('cross').hidden = !(fps || (mode === 'play' && cam === 'shoulder'));
  const y = 2 * Math.log(2) / 0.08, j = swayV + sway * y, ex = Math.exp(-y * dt); // critically damped spring
  [sway, swayV] = [ex * (sway + j * dt), ex * (swayV - j * y * dt)];
  const bob = travelled * Math.PI / 0.8;
  weapon.position.set(Math.min(0.16, camera.aspect * 0.14) + sway + Math.sin(bob) * 0.008 * moving, -0.17 - Math.abs(Math.cos(bob)) * 0.012 * moving, -0.5);
  if (mode === 'inspect' && current) { const d = current.getClip().duration; if (d) { $('scrub').value = current.time % d / d; $('ot').textContent = `${(current.time % d).toFixed(2)} / ${d.toFixed(2)} s`; } }
  camera.near = fps ? Math.max(0.02, h * 0.02) : 0.05; camera.updateProjectionMatrix();
}
new ResizeObserver(() => { const r = $('view').getBoundingClientRect(); renderer.setSize(r.width, r.height, false); camera.aspect = r.width / Math.max(r.height, 1); }).observe($('view'));
show(mannequin(), 'Test mannequin', []);
say('Built-in test mannequin. Tap "Open model" to try your own GLB; it stays on your device.');
renderer.setAnimationLoop(t => { clock.update(t); step(Math.min(clock.getDelta(), 0.05)); renderer.render(scene, camera); });
window.preview = { load, step, renderer, scene, camera, actor, keys, setMode, motion: () => ({ speed: Math.hypot(...vel), phase, weights, map: { ...map }, gait, clips: clips.map(a => a.name), bones: Object.keys(bones), running: actions.map((a, i) => a.isScheduled() ? [i, +a.getEffectiveWeight().toFixed(2)] : null).filter(Boolean) }) };
