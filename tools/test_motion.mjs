// Tests the viewer's motion logic. usage: node tools/test_motion.mjs
import assert from 'node:assert/strict';
import { gaitWeights, cycleRate, approach, mapBones, strideInfo, directionWeights } from '../skills/web3d-gltf/assets/preview/motion.js';
const near = (a, b, e = 1e-6) => assert.ok(Math.abs(a - b) < e, `${a} != ${b}`);

assert.deepEqual(gaitWeights(0, 1.5, 4.5), { idle: 1, walk: 0, run: 0 });
assert.deepEqual(gaitWeights(1.5, 1.5, 4.5), { idle: 0, walk: 1, run: 0 });
assert.deepEqual(gaitWeights(9, 1.5, 4.5), { idle: 0, walk: 0, run: 1 });
near(gaitWeights(3, 1.5, 4.5).run, 0.5);

// cycles per second so that the feet cover the ground: speed / stride length
near(cycleRate(1.5, gaitWeights(1.5, 1.5, 4.5), 1.4, 3.2), 1.5 / 1.4);
near(cycleRate(3, gaitWeights(3, 1.5, 4.5), 1.4, 3.2), 3 / 2.3);
assert.equal(cycleRate(0, gaitWeights(0, 1.5, 4.5), 1.4, 3.2), 0);

near(approach([0, 0], [3, 4], 10, 0.1)[0], 0.6);
assert.deepEqual(approach([0, 0], [0, 0], 10, -0.001), [0, 0]); // a first frame can have a negative time step
assert.deepEqual(approach([1, 0], [2, 0], 10, -0.001), [1, 0]);
assert.deepEqual(approach([3, 4], [3, 4], 10, 0.1), [3, 4]);

const rigs = {
  mixamo: ['mixamorig:Hips', 'mixamorig:Spine', 'mixamorig:Spine2', 'mixamorig:Head', 'mixamorig:LeftUpLeg', 'mixamorig:LeftLeg', 'mixamorig:LeftFoot', 'mixamorig:RightUpLeg', 'mixamorig:RightLeg', 'mixamorig:RightFoot', 'mixamorig:LeftShoulder', 'mixamorig:LeftArm', 'mixamorig:LeftForeArm', 'mixamorig:RightArm', 'mixamorig:RightForeArm'],
  sanitized: ['mixamorigHips', 'mixamorigSpine', 'mixamorigSpine2', 'mixamorigHead', 'mixamorigLeftUpLeg', 'mixamorigLeftLeg', 'mixamorigLeftFoot', 'mixamorigRightUpLeg', 'mixamorigRightLeg', 'mixamorigRightFoot', 'mixamorigLeftShoulder', 'mixamorigLeftArm', 'mixamorigLeftForeArm', 'mixamorigRightArm', 'mixamorigRightForeArm'],
  blender: ['pelvis', 'spine_01', 'spine_03', 'head', 'thigh_l', 'calf_l', 'foot_l', 'thigh_r', 'calf_r', 'foot_r', 'clavicle_l', 'upperarm_l', 'lowerarm_l', 'upperarm_r', 'lowerarm_r'],
  dotted: ['hips', 'spine', 'chest', 'head', 'thighL', 'shinL', 'footL', 'thighR', 'shinR', 'footR', 'shoulderL', 'upper_armL', 'forearmL', 'upper_armR', 'forearmR'],
  vrm: ['J_Bip_C_Hips', 'J_Bip_C_Spine', 'J_Bip_C_Chest', 'J_Bip_C_Head', 'J_Bip_L_UpperLeg', 'J_Bip_L_LowerLeg', 'J_Bip_L_Foot', 'J_Bip_R_UpperLeg', 'J_Bip_R_LowerLeg', 'J_Bip_R_Foot', 'J_Bip_L_Shoulder', 'J_Bip_L_UpperArm', 'J_Bip_L_LowerArm', 'J_Bip_R_UpperArm', 'J_Bip_R_LowerArm'],
};
for (const [rig, names] of Object.entries(rigs)) {
  const m = mapBones(names);
  for (const key of ['hips', 'spine', 'head', 'thighL', 'shinL', 'footL', 'thighR', 'shinR', 'footR', 'upperArmL', 'foreArmL', 'upperArmR', 'foreArmR']) assert.ok(m[key], `${rig}: ${key} missing`);
  assert.equal(m.upperArmL, names[11], `${rig}: shoulder taken for upper arm`);
  assert.equal(m.shinL, names[5], rig);
}
assert.equal(mapBones(['Bone', 'Bone.001']).hips, undefined);

// a synthetic gait: each foot slides back at 1.4 m/s while down, swings forward while up
const N = 40, T = 1.0, frames = o => Array.from({ length: N }, (_, i) => {
  const p = (i / N + o) % 1;
  return p < 0.5 ? { y: 0.05, z: 0.35 - 1.4 * p * T } : { y: 0.05 + 0.2 * Math.sin((p - 0.5) * 2 * Math.PI), z: -0.35 + 1.4 * (p - 0.5) * T };
});
const info = strideInfo(frames(0), frames(0.5), T);
near(info.speed, 1.4, 0.05); near(info.stride, 1.4, 0.05); near(info.start, 0, 0.051);
near(strideInfo(frames(0.25), frames(0.75), T).start, 0.75, 0.051);
assert.equal(strideInfo(frames(0).map(f => ({ y: 0, z: 0 })), frames(0).map(f => ({ y: 0, z: 0 })), T), null);

assert.deepEqual(directionWeights(0, 1), { fwd: 1, back: 0, left: 0, right: 0 });
assert.deepEqual(directionWeights(1, 0), { fwd: 0, back: 0, left: 0, right: 1 });
near(directionWeights(-1, -1).back, 0.5); near(directionWeights(-1, -1).left, 0.5);
console.log('motion.js: all checks passed');
