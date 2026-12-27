// Tests for the viewer's pure logic: node tools/test_editor.mjs
import assert from 'node:assert/strict';
import * as E from '../skills/web3d-gltf/assets/preview/editor-core.js';

const near = (a, b) => assert.ok(Math.abs(a - b) < 1e-9, `${a} != ${b}`);
const key = (code, mods = {}) => E.keyAction({ code, ...mods });

// Blender's view keys, on the numpad and on the number row
assert.equal(key('Numpad1'), 'view:front'); assert.equal(key('Digit3'), 'view:right'); assert.equal(key('Numpad7'), 'view:top');
assert.equal(key('Numpad1', { ctrlKey: true }), 'view:back'); assert.equal(key('Digit7', { ctrlKey: true }), 'view:bottom');
assert.equal(key('Numpad5'), 'ortho'); assert.equal(key('Home'), 'frameAll'); assert.equal(key('NumpadDecimal'), 'frameSelected'); assert.equal(key('Period'), 'frameSelected');
assert.equal(key('KeyG'), 'tool:translate'); assert.equal(key('KeyR'), 'tool:rotate'); assert.equal(key('KeyS'), 'tool:scale');
assert.equal(key('KeyG', { altKey: true }), 'reset:translate');
assert.equal(key('KeyZ', { ctrlKey: true }), 'undo'); assert.equal(key('KeyZ', { ctrlKey: true, shiftKey: true }), 'redo'); assert.equal(key('KeyZ', { metaKey: true }), 'undo');
assert.equal(key('KeyZ'), 'shading:next'); assert.equal(key('Space'), 'play'); assert.equal(key('ArrowRight'), 'frame:next');
assert.equal(key('ArrowUp'), 'key:next'); assert.equal(key('ArrowLeft', { shiftKey: true }), 'frame:start');
assert.equal(key('KeyH'), 'hide'); assert.equal(key('KeyH', { altKey: true }), 'showAll'); assert.equal(key('KeyN'), 'sidebar'); assert.equal(key('KeyT'), 'toolbar');
assert.equal(key('KeyR', { ctrlKey: true }), null); // the browser keeps reload

// views: orbit angles; front looks down -Z at a model that faces +Z
assert.deepEqual(E.VIEWS.front, { yaw: 0, pitch: 0, label: 'Front' });
near(E.VIEWS.right.yaw, Math.PI / 2); near(E.VIEWS.top.pitch, Math.PI / 2); near(E.VIEWS.bottom.pitch, -Math.PI / 2);
assert.equal(E.viewName(0, 0, true), 'Front Orthographic'); assert.equal(E.viewName(0.3, 0.2, false), 'User Perspective');

// outliner rows: depth, collapsing, search keeps the path to a hit
const tree = { id: 1, name: 'Scene', children: [{ id: 2, name: 'Armature', children: [{ id: 3, name: 'Hips', children: [{ id: 4, name: 'Head', children: [] }] }] }, { id: 5, name: 'Body', children: [] }] };
const names = rows => rows.map(r => `${r.depth}:${r.node.name}`);
assert.deepEqual(names(E.rows(tree, new Set(), '')), ['0:Scene', '1:Armature', '2:Hips', '3:Head', '1:Body']);
assert.deepEqual(names(E.rows(tree, new Set([2]), '')), ['0:Scene', '1:Armature', '1:Body']);
assert.deepEqual(names(E.rows(tree, new Set([2]), 'hea')), ['0:Scene', '1:Armature', '2:Hips', '3:Head']);
assert.deepEqual(E.rows(tree, new Set(), 'zzz'), []);
assert.deepEqual(E.pathTo(tree, 4), [1, 2, 3]);

// undo and redo
const h = E.history(3); const log = [];
const edit = n => h.push({ undo: () => log.push('u' + n), redo: () => log.push('r' + n) });
for (const n of [1, 2, 3, 4]) edit(n);
assert.ok(h.undo()); assert.ok(h.undo()); assert.ok(h.redo()); assert.deepEqual(log, ['u4', 'u3', 'r3']);
edit(5); assert.equal(h.redo(), false);                      // a new edit drops the redo branch
log.length = 0; while (h.undo()); assert.deepEqual(log, ['u5', 'u3', 'u2']); // only the last 3 are kept
h.clear(); assert.equal(h.undo(), false);

// frames and keyframes
assert.equal(E.frameOf(0.5, 30), 15); near(E.timeOf(15, 30), 0.5);
near(E.stepFrame(0.5, 1, 1, 30), 16 / 30); near(E.stepFrame(0, -1, 1, 30), 1); near(E.stepFrame(1, 1, 1, 30), 0);
const times = E.keyTimes([{ times: [0, 0.5, 1] }, { times: [0.25, 0.5000001] }]);
assert.deepEqual(times, [0, 0.25, 0.5, 1]);
assert.equal(E.nextKey(times, 0.25, 1), 0.5); assert.equal(E.nextKey(times, 0.25, -1), 0); assert.equal(E.nextKey(times, 1, 1), 0); assert.equal(E.nextKey(times, 0, -1), 1);
assert.equal(E.nextKey([], 0.3, 1), 0.3);

// typed values during a modal transform
assert.equal(E.typed('', 'Digit1'), '1'); assert.equal(E.typed('1', 'Period'), '1.'); assert.equal(E.typed('1.', 'Numpad5'), '1.5');
assert.equal(E.typed('1.5', 'Minus'), '-1.5'); assert.equal(E.typed('-1.5', 'Backspace'), '-1.'); assert.equal(E.typed('1.', 'Period'), '1.'); assert.equal(E.typed('2', 'KeyQ'), null);

console.log('editor-core.js: all checks passed');
