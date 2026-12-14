// Pose an object floating on the water: local -> world matrix.
import * as THREE from 'three';

const RAD = Math.PI / 180;

// The object sits at its draft: its lowest point (bbox.min y, before turn, tilt and following the water) lies
// `draft` below the water level at its centre; negative values lift it out of the water.
export function poseObject(obj, bbox, water, follow) {
  const { x, z, turn = 0, tilt = [0, 0], draft = 0 } = obj;
  const rTurn = new THREE.Matrix4().makeRotationY(turn * RAD);

  // Average the water normal over a 3x3 grid of the turned footprint.
  const xs = [bbox.min[0], (bbox.min[0] + bbox.max[0]) / 2, bbox.max[0]];
  const zs = [bbox.min[2], (bbox.min[2] + bbox.max[2]) / 2, bbox.max[2]];
  const avg = new THREE.Vector3();
  for (const px of xs) for (const pz of zs) {
    const p = new THREE.Vector3(px, 0, pz).applyMatrix4(rTurn);
    avg.add(new THREE.Vector3(...water.normal(x + p.x, z + p.z)));
  }
  avg.normalize();
  const qFollow = new THREE.Quaternion().slerp(
    new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0, 1, 0), avg), follow);

  const rTilt = new THREE.Matrix4().makeRotationZ(tilt[1] * RAD)
    .multiply(new THREE.Matrix4().makeRotationX(tilt[0] * RAD));

  return new THREE.Matrix4()
    .makeTranslation(x, water.height(x, z) - bbox.min[1] - draft, z)
    .multiply(new THREE.Matrix4().makeRotationFromQuaternion(qFollow))
    .multiply(rTilt)
    .multiply(rTurn);
}
