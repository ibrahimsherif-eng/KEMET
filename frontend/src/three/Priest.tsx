import { useFrame, useLoader } from '@react-three/fiber';
import { useMemo, useRef } from 'react';
import { MathUtils, Mesh } from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { advanceMotion, initialMotion, type GuideMood } from './guideMotion';

/** Audio-driven poses without the repeating embedded performance. */
export default function Priest({ level, mood, reduced }: {
  level: number; mood: GuideMood; reduced: boolean;
}) {
  const gltf = useLoader(GLTFLoader, '/models/kemet_final.glb');
  const model = useMemo(() => gltf.scene.clone(true), [gltf.scene]);
  const motion = useRef(initialMotion());
  const parts = useMemo(() => ({
    head: model.getObjectByName('Head'),
    mouth: ['MouthControl_lip', 'MouthControl_skinShadow'].map(name => model.getObjectByName(name) as Mesh),
    eyes: ['Head_dark', 'Head_eye', 'Head_kohl'].map(name => model.getObjectByName(name) as Mesh),
  }), [model]);
  useFrame((_, delta) => {
    const pose = advanceMotion(motion.current, mood, level, Math.min(delta, .05), reduced);
    if (parts.head) {
      parts.head.rotation.x = MathUtils.damp(parts.head.rotation.x, pose.pitch, 7, delta);
      parts.head.rotation.z = MathUtils.damp(parts.head.rotation.z, pose.tilt, 7, delta);
    }
    for (const part of parts.mouth) {
      if (part?.morphTargetInfluences?.length) part.morphTargetInfluences[0] = pose.mouth;
    }
    for (const part of parts.eyes) {
      if (part?.morphTargetInfluences?.length) part.morphTargetInfluences[0] = pose.blink;
    }
  });
  return <primitive object={model} />;
}
