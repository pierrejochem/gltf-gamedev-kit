// Tests the viewer's motion logic. usage: node tools/test_motion.mjs
import assert from 'node:assert/strict';
import { gaitWeights, cycleRate, approach, mapBones, strideInfo, directionWeights, jumpPose, jumpLegs, solveTwoBone, leanFor, spring, quadChains } from '../skills/web3d-gltf/assets/preview/motion.js';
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

// Khronos CesiumMan numbers its joints instead of naming the parts
const cesium = mapBones(['Skeleton_torso_joint_1', 'Skeleton_torso_joint_2', 'torso_joint_3', 'Skeleton_neck_joint_2', 'leg_joint_L_1', 'leg_joint_L_2', 'leg_joint_L_3', 'leg_joint_R_1', 'leg_joint_R_2', 'leg_joint_R_3',
  'Skeleton_arm_joint_L__4_', 'Skeleton_arm_joint_L__3_', 'Skeleton_arm_joint_L__2_', 'Skeleton_arm_joint_R', 'Skeleton_arm_joint_R__2_', 'Skeleton_arm_joint_R__3_']);
assert.deepEqual([cesium.hips, cesium.thighL, cesium.shinL, cesium.footL, cesium.footR], ['Skeleton_torso_joint_1', 'leg_joint_L_1', 'leg_joint_L_2', 'leg_joint_L_3', 'leg_joint_R_3']);
assert.deepEqual([cesium.upperArmL, cesium.foreArmL, cesium.upperArmR, cesium.foreArmR], ['Skeleton_arm_joint_L__4_', 'Skeleton_arm_joint_L__3_', 'Skeleton_arm_joint_R', 'Skeleton_arm_joint_R__2_']);

// a jump: crouch, leave the ground, rise nose up, fall nose down, land and settle
const jump = Array.from({ length: 200 }, (_, i) => jumpPose(i * 0.008)).filter(Boolean);
assert.ok(jump[0].lift === 0 && jumpPose(0.06).squash > 0.9 && jumpPose(0.06).lift === 0, 'crouches before take-off');
near(Math.max(...jump.map(p => p.lift)), 4.2 ** 2 / (2 * 9.81), 1e-3);
assert.ok(jumpPose(0.12 + 0.2).pitch > 0.5 && jumpPose(0.12 + 0.65).pitch < -0.5, 'nose up, then nose down');
assert.ok(jumpPose(0.12 + 0.856 + 0.1).squash > 0.9, 'absorbs the landing');
assert.equal(jumpPose(2), null);
for (const key of ['lift', 'pitch', 'tuck', 'reach', 'squash']) for (let i = 1; i < jump.length; i++) assert.ok(Math.abs(jump[i][key] - jump[i - 1][key]) < 0.25, `${key} snaps at sample ${i}`);
assert.ok(Math.abs(jump.at(-1).squash) < 0.1 && Math.abs(jump.at(-1).pitch) < 0.1);

// four-legged rigs without a jump clip get their legs posed
assert.deepEqual(jumpLegs(['b_LeftUpperArm_09', 'b_LeftForeArm_010', 'b_LeftLeg01_015', 'b_LeftLeg02_016', 'b_Tail01_012']),
  [['b_LeftUpperArm_09', 'frontUpper'], ['b_LeftForeArm_010', 'frontLower'], ['b_LeftLeg01_015', 'hindUpper'], ['b_LeftLeg02_016', 'hindLower']]);

// two-bone IK: the foot reaches the target, the bones keep their length, the knee bends the same way
const dist = (p, q) => Math.hypot(p[0] - q[0], p[1] - q[1], p[2] - q[2]);
const hip = [0, 1, 0], knee = [0, 0.5, 0.05], foot = [0, 0, 0];
for (const target of [[0, 0.2, 0], [0, 0.3, 0.25], [0.2, 0.15, -0.1]]) {
  const r = solveTwoBone(hip, knee, foot, target);
  near(dist(r.end, target), 0, 1e-6); near(dist(hip, r.knee), dist(hip, knee), 1e-6); near(dist(r.knee, r.end), dist(knee, foot), 1e-6);
  assert.ok(r.knee[2] > (hip[2] + r.end[2]) / 2, 'knee stays in front');
}
const far = solveTwoBone(hip, knee, foot, [0, -3, 0]); // out of reach: stretch towards it, never break
near(dist(hip, far.end), dist(hip, knee) + dist(knee, foot), 1e-3); assert.ok(far.knee.every(Number.isFinite));
assert.ok(solveTwoBone(hip, [0, 0.5, 0], foot, [0, 0.3, 0]).knee.every(Number.isFinite), 'a perfectly straight leg');

// lean into acceleration like a body balancing: atan(a / g), limited
near(leanFor(0, 0).pitch, 0); near(leanFor(0, 0).roll, 0);
assert.ok(leanFor(0, 6).pitch > 0 && leanFor(0, -6).pitch < 0 && leanFor(6, 0).roll > 0);
assert.ok(Math.abs(leanFor(0, 500).pitch) <= 0.3);

// an underdamped spring overshoots, then settles, and stays stable on a long frame
let [x, v] = [0, 0], peak = 0;
for (let i = 0; i < 240; i++) { [x, v] = spring(x, v, 1, 2, 0.35, 1 / 60); peak = Math.max(peak, x); }
assert.ok(peak > 1.1 && Math.abs(x - 1) < 0.02, `spring ${peak} ${x}`);
assert.ok(Math.abs(spring(0, 0, 1, 2, 0.35, 5)[0] - 1) < 0.1);

// the four leg chains of a quadruped, hip to paw
const fox = ['b_LeftUpperArm_09', 'b_LeftForeArm_010', 'b_LeftHand_011', 'b_RightUpperArm_06', 'b_RightForeArm_07', 'b_RightHand_08',
  'b_LeftLeg01_015', 'b_LeftLeg02_016', 'b_LeftFoot01_017', 'b_LeftFoot02_018', 'b_RightLeg01_019', 'b_RightLeg02_020', 'b_RightFoot01_021'];
assert.deepEqual(quadChains(fox).map(c => c.join(' ')), ['b_LeftUpperArm_09 b_LeftForeArm_010 b_LeftHand_011', 'b_RightUpperArm_06 b_RightForeArm_07 b_RightHand_08',
  'b_LeftLeg01_015 b_LeftLeg02_016 b_LeftFoot01_017', 'b_RightLeg01_019 b_RightLeg02_020 b_RightFoot01_021']);

// three.js drops the dot from Blender's "thigh.l", so the side is a bare trailing letter
const bare = mapBones(['pelvis', 'spine_01', 'head', 'thighl', 'calfl', 'footl', 'thighr', 'calfr', 'footr', 'upperarml', 'lowerarml', 'upperarmr', 'lowerarmr', 'balll', 'ballr']);
assert.deepEqual([bare.thighL, bare.shinL, bare.footR, bare.upperArmL, bare.foreArmR], ['thighl', 'calfl', 'footr', 'upperarml', 'lowerarmr']);
assert.equal(mapBones(['tail', 'heel']).footL, undefined); // no partner, no side
console.log('motion.js: all checks passed');
