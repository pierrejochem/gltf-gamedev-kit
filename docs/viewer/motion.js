// Character motion logic for the preview: pure functions, no rendering. Tests: tools/test_motion.mjs
const clamp = (v, a, b) => Math.min(b, Math.max(a, v));

// speed (m/s) -> how much idle, walk and run to show
export function gaitWeights(speed, walk, run) {
  if (speed <= walk) { const t = clamp(speed / walk, 0, 1); return { idle: 1 - t, walk: t, run: 0 }; }
  const t = clamp((speed - walk) / Math.max(run - walk, 0.01), 0, 1);
  return { idle: 0, walk: 1 - t, run: t };
}

// gait cycles per second at which the planted foot stays put: speed / blended stride length
export function cycleRate(speed, w, walkStride, runStride) {
  const moving = w.walk + w.run;
  if (speed <= 0 || moving <= 0) return 0;
  const stride = (w.walk * walkStride + w.run * runStride) / moving;
  // below walking speed the pose blends with idle, so shorter steps at a steadier pace
  return speed / (stride * clamp(moving, 0.35, 1));
}

// move a 2D velocity towards a target with a limited acceleration
export function approach(v, target, accel, dt) {
  const dx = target[0] - v[0], dz = target[1] - v[1], d = Math.hypot(dx, dz), step = Math.max(accel * dt, 0);
  return d <= step ? [...target] : [v[0] + dx / d * step, v[1] + dz / d * step];
}

// blend of forward, back and strafe clips for a direction in character space (x right, z forward)
export function directionWeights(x, z) {
  const sum = Math.abs(x) + Math.abs(z) || 1;
  return { fwd: Math.max(z, 0) / sum, back: Math.max(-z, 0) / sum, left: Math.max(-x, 0) / sum, right: Math.max(x, 0) / sum };
}

// find the bones of a humanoid by name: Mixamo, Blender/Unreal, Rigify-like, VRM and plain names
export function mapBones(names) {
  const all = new Set(names);
  const tidy = names.map(n => {
    let s = n.replace(/^.*:/, '').replace(/^(mixamorig\d*|J_Bip_|J_Adj_|DEF[-_.]?|Bip0?1[ _]?)/i, '');
    let side = '';
    let m = s.match(/^(left|right)[ _.-]?/i) || s.match(/^([LR])[ _.-]/);
    if (m) { side = m[1][0].toUpperCase(); s = s.slice(m[0].length); }
    else if ((m = s.match(/[ _.-](left|right|l|r)$/i) || s.match(/(Left|Right|L|R)$/))) { side = m[1][0].toUpperCase(); s = s.slice(0, -m[0].length); }
    else if (/^C[ _]/.test(s)) s = s.slice(2);
    // "thighl" next to "thighr": a side letter whose separator was stripped
    else if (/[a-z][lr]$/.test(n) && all.has(n.slice(0, -1) + (n.endsWith('l') ? 'r' : 'l'))) { side = n.slice(-1).toUpperCase(); s = s.slice(0, -1); }
    return { name: n, side, part: s.toLowerCase().replace(/[^a-z0-9]/g, '') };
  });
  const out = {};
  const pick = (key, side, ...patterns) => {
    for (const re of patterns) { const hit = tidy.find(b => b.side === side && re.test(b.part)); if (hit) { out[key] = hit.name; return; } }
  };
  pick('hips', '', /^(hips?|pelvis)$/);
  pick('spine', '', /^spine0*1?$/, /^(spine|torso|abdomen)/);
  pick('chest', '', /^(upperchest|chest)$/, /^spine0*[23]$/);
  pick('head', '', /^head$/);
  for (const s of ['L', 'R']) {
    pick('thigh' + s, s, /^(upleg|upperleg|thigh)$/);
    pick('shin' + s, s, /^(leg|lowerleg|shin|calf)$/);
    pick('foot' + s, s, /^foot$/);
    pick('upperArm' + s, s, /^(upperarm|arm)$/);
    pick('foreArm' + s, s, /^(forearm|lowerarm)$/);
  }
  // Khronos CesiumMan numbers its joints instead of naming the parts
  const numbered = { hips: 'Skeleton_torso_joint_1', spine: 'Skeleton_torso_joint_2', chest: 'torso_joint_3', head: 'Skeleton_neck_joint_2',
    thighL: 'leg_joint_L_1', shinL: 'leg_joint_L_2', footL: 'leg_joint_L_3', thighR: 'leg_joint_R_1', shinR: 'leg_joint_R_2', footR: 'leg_joint_R_3',
    upperArmL: 'Skeleton_arm_joint_L__4_', foreArmL: 'Skeleton_arm_joint_L__3_', upperArmR: 'Skeleton_arm_joint_R', foreArmR: 'Skeleton_arm_joint_R__2_' };
  for (const [key, name] of Object.entries(numbered)) if (!out[key] && names.includes(name)) out[key] = name;
  return out;
}

// Jump by time since the button press: crouch, flight, landing. lift in metres; pitch (+ nose up),
// tuck (legs folded), reach (+ pushing off, - reaching down) and squash are -1..1. null when over.
export const JUMP = { crouch: 0.12, speed: 4.2, gravity: 9.81, land: 0.2 };
export function jumpPose(t) {
  const { crouch, speed, gravity, land } = JUMP, air = 2 * speed / gravity, pose = { lift: 0, pitch: 0, tuck: 0, reach: 0, squash: 0, airborne: false };
  if (t < crouch) pose.squash = Math.sin(Math.PI * Math.max(t, 0) / crouch);
  else if (t < crouch + air) {
    const s = t - crouch, u = s / air;
    pose.lift = Math.max(0, speed * s - gravity * s * s / 2);
    pose.pitch = pose.reach = Math.sin(2 * Math.PI * u);
    pose.tuck = Math.sin(Math.PI * u); pose.airborne = true;
  } else if (t < crouch + air + land) pose.squash = Math.sin(Math.PI * (t - crouch - air) / land);
  else return null;
  return pose;
}

// legs of a four-legged rig, by bone name, for posing a jump it has no clip for
export function jumpLegs(names) {
  const parts = [['frontLower', /fore_?arm/i], ['frontUpper', /upper_?arm/i], ['hindUpper', /leg_?0?1(?![0-9])|thigh|up_?leg/i], ['hindLower', /leg_?0?2|shin|calf/i]];
  return names.flatMap(n => { const hit = parts.find(([, re]) => re.test(n)); return hit ? [[n, hit[0]]] : []; });
}

// From one sampled cycle of both feet ({y up, z forward} relative to the character):
// ground speed the clip was made for, stride length, and the phase where the left foot plants.
export function strideInfo(left, right, duration) {
  const n = left.length, dt = duration / n, speeds = [];
  let start = 0, contact = null;
  for (const foot of [left, right]) {
    const low = Math.min(...foot.map(f => f.y)), high = Math.max(...foot.map(f => f.y));
    const down = foot.map(f => f.y <= low + Math.max((high - low) * 0.2, 0.005));
    for (let i = 0; i < n; i++) {
      const j = (i + 1) % n;
      if (down[i] && down[j] && foot[j].z < foot[i].z) speeds.push((foot[i].z - foot[j].z) / dt);
    }
    contact ||= down;
  }
  if (speeds.length < 3) return null;
  speeds.sort((a, b) => a - b);
  const speed = speeds[speeds.length >> 1];
  if (speed < 0.05) return null;
  // the plant is the start of the longest stretch with the left foot down, reached furthest forward
  let best = -Infinity;
  for (let i = 0; i < n; i++) if (contact[i] && left[i].z > best) { best = left[i].z; start = i / n; }
  return { speed, stride: speed * duration, start };
}

// Analytic two-bone IK (law of cosines). a = hip, b = knee, c = foot, t = where the foot should be,
// all [x, y, z]. The knee keeps bending towards the side it already bends to.
export function solveTwoBone(a, b, c, t) {
  const sub = (p, q) => [p[0] - q[0], p[1] - q[1], p[2] - q[2]], dot = (p, q) => p[0] * q[0] + p[1] * q[1] + p[2] * q[2];
  const add = (p, q, k) => [p[0] + q[0] * k, p[1] + q[1] * k, p[2] + q[2] * k], len = p => Math.hypot(...p);
  const unit = p => { const l = len(p); return l > 1e-9 ? [p[0] / l, p[1] / l, p[2] / l] : null; };
  const upper = len(sub(b, a)), lower = len(sub(c, b));
  const dir = unit(sub(t, a)) || unit(sub(c, a)) || [0, -1, 0];
  const d = clamp(len(sub(t, a)), Math.abs(upper - lower) + 1e-5, upper + lower - 1e-5);
  // the part of the current knee offset that is square to the new hip-foot line; forward if the leg is straight
  const off = p => add(p, dir, -dot(p, dir));
  // where the knee sticks out from the old hip-foot line, carried over to the new one
  const was = unit(sub(c, a)) || dir, pole = add(sub(b, a), was, -dot(sub(b, a), was));
  const bend = (len(pole) > 1e-5 && unit(off(pole))) || unit(off([0, 0, 1])) || unit(off([1, 0, 0]));
  const along = (upper * upper - lower * lower + d * d) / (2 * d), out = Math.sqrt(Math.max(upper * upper - along * along, 0));
  return { knee: add(add(a, dir, along), bend, out), end: add(a, dir, d) };
}

// lean angles (rad) that balance a horizontal acceleration (x right, z forward, m/s²)
export function leanFor(ax, az, gain = 0.6, limit = 0.3) {
  const angle = a => clamp(Math.atan(a / 9.81) * gain, -limit, limit);
  return { pitch: angle(az), roll: angle(ax) };
}

// damped spring step, for follow-through: frequency in Hz, damping 1 = no overshoot
export function spring(x, v, target, freq, damping, dt) {
  const w = 2 * Math.PI * freq, n = Math.max(1, Math.ceil(dt * 120)), h = Math.min(dt / n, 1 / 60);
  for (let i = 0; i < Math.min(n, 600); i++) { v += (w * w * (target - x) - 2 * damping * w * v) * h; x += v * h; }
  return [x, v];
}

// hip-knee-paw chains of a four-legged rig, front pair first
export function quadChains(names) {
  const chains = [];
  for (const [upper, lower, end] of [[/upper_?arm/i, /fore_?arm/i, /hand|front_?paw/i], [/leg_?0?1(?![0-9])|thigh|up_?leg/i, /leg_?0?2|shin|calf/i, /foot|hind_?paw/i]])
    for (const side of [/left|[_.]l([_.]|$)/i, /right|[_.]r([_.]|$)/i]) {
      const chain = [upper, lower, end].map(re => names.find(n => side.test(n) && re.test(n)));
      if (chain.every(Boolean)) chains.push(chain);
    }
  return chains;
}
