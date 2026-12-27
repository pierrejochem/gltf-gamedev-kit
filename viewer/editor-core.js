// Pure logic of the viewer's editor: key map, views, outliner rows, undo, frames. No DOM, no three.js.

const H = Math.PI / 2;
export const VIEWS = {
  front: { yaw: 0, pitch: 0, label: 'Front' }, back: { yaw: Math.PI, pitch: 0, label: 'Back' },
  right: { yaw: H, pitch: 0, label: 'Right' }, left: { yaw: -H, pitch: 0, label: 'Left' },
  top: { yaw: 0, pitch: H, label: 'Top' }, bottom: { yaw: 0, pitch: -H, label: 'Bottom' },
};
export function viewName(yaw, pitch, ortho) {
  const hit = Object.values(VIEWS).find(v => Math.abs(v.yaw - yaw) < 1e-4 && Math.abs(v.pitch - pitch) < 1e-4);
  return `${hit ? hit.label : 'User'} ${ortho ? 'Orthographic' : 'Perspective'}`;
}

const DIGIT_VIEW = { 1: ['front', 'back'], 3: ['right', 'left'], 7: ['top', 'bottom'] };
const PLAIN = { Home: 'frameAll', Period: 'frameSelected', NumpadDecimal: 'frameSelected', KeyG: 'tool:translate', KeyR: 'tool:rotate', KeyS: 'tool:scale', KeyW: 'tool:select', KeyZ: 'shading:next', Space: 'play', ArrowRight: 'frame:next', ArrowLeft: 'frame:prev', ArrowUp: 'key:next', ArrowDown: 'key:prev', KeyH: 'hide', KeyN: 'sidebar', KeyT: 'toolbar', KeyA: 'deselect' };
export function keyAction({ code, ctrlKey, metaKey, shiftKey, altKey }) {
  const digit = /^(?:Digit|Numpad)(\d)$/.exec(code)?.[1];
  if (DIGIT_VIEW[digit] && !altKey && !metaKey) return 'view:' + DIGIT_VIEW[digit][ctrlKey ? 1 : 0];
  if (ctrlKey || metaKey) return code === 'KeyZ' ? (shiftKey ? 'redo' : 'undo') : code === 'KeyY' ? 'redo' : null;
  if (digit === '5') return 'ortho';
  if (altKey) return { KeyG: 'reset:translate', KeyR: 'reset:rotate', KeyS: 'reset:scale', KeyH: 'showAll' }[code] || null;
  if (shiftKey) return { ArrowLeft: 'frame:start', ArrowRight: 'frame:end' }[code] || null;
  return PLAIN[code] || null;
}

// Flat list of the visible outliner rows. A search opens whatever leads to a hit.
export function rows(root, collapsed, search) {
  const want = search.trim().toLowerCase();
  const walk = (node, depth) => {
    const open = want || !collapsed.has(node.id);
    const below = open ? node.children.flatMap(c => walk(c, depth + 1)) : [];
    if (want && !below.length && !node.name.toLowerCase().includes(want)) return [];
    return [{ node, depth }, ...below];
  };
  return walk(root, 0);
}
export function pathTo(root, id, trail = []) {
  if (root.id === id) return trail;
  for (const c of root.children) { const p = pathTo(c, id, [...trail, root.id]); if (p) return p; }
  return null;
}

export function history(limit = 100) {
  let done = [], undone = [];
  return {
    push(edit) { done.push(edit); if (done.length > limit) done.shift(); undone = []; },
    undo() { const e = done.pop(); if (!e) return false; e.undo(); undone.push(e); return true; },
    redo() { const e = undone.pop(); if (!e) return false; e.redo(); done.push(e); return true; },
    clear() { done = []; undone = []; },
  };
}

export const frameOf = (time, fps) => Math.round(time * fps);
export const timeOf = (frame, fps) => frame / fps;
export function stepFrame(time, dir, duration, fps) {
  const last = Math.max(0, frameOf(duration, fps)), f = frameOf(time, fps) + dir;
  return Math.min(duration, timeOf(f > last ? 0 : f < 0 ? last : f, fps));
}
// all key times of some tracks, sorted, merged within a tenth of a millisecond
export function keyTimes(tracks) {
  const all = tracks.flatMap(t => Array.from(t.times)).sort((a, b) => a - b);
  return all.filter((t, i) => !i || t - all[i - 1] > 1e-4);
}
export function nextKey(times, time, dir) {
  if (!times.length) return time;
  const hit = dir > 0 ? times.find(t => t > time + 1e-4) : times.findLast(t => t < time - 1e-4);
  return hit ?? (dir > 0 ? times[0] : times[times.length - 1]);
}

// the number typed while moving, rotating or scaling; null if the key is not part of a number
export function typed(text, code) {
  const digit = /^(?:Digit|Numpad)(\d)$/.exec(code)?.[1];
  if (digit) return text + digit;
  if (code === 'Period' || code === 'NumpadDecimal' || code === 'Comma') return text.includes('.') ? text : text + '.';
  if (code === 'Minus' || code === 'NumpadSubtract') return text.startsWith('-') ? text.slice(1) : '-' + text;
  if (code === 'Backspace') return text.slice(0, -1);
  return null;
}
