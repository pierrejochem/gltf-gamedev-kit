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
  const tidy = names.map(n => {
    let s = n.replace(/^.*:/, '').replace(/^(mixamorig\d*|J_Bip_|J_Adj_|DEF[-_.]?|Bip0?1[ _]?)/i, '');
    let side = '';
    let m = s.match(/^(left|right)[ _.-]?/i) || s.match(/^([LR])[ _.-]/);
    if (m) { side = m[1][0].toUpperCase(); s = s.slice(m[0].length); }
    else if ((m = s.match(/[ _.-](left|right|l|r)$/i) || s.match(/(Left|Right|L|R)$/))) { side = m[1][0].toUpperCase(); s = s.slice(0, -m[0].length); }
    else if (/^C[ _]/.test(s)) s = s.slice(2);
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
  return out;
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
