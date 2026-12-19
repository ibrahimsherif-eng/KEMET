import { Canvas } from '@react-three/fiber';
import { Component, Suspense, type ReactNode } from 'react';

class SceneBoundary extends Component<{ children: ReactNode }, { failed: boolean }> {
  state = { failed: false };
  static getDerivedStateFromError() { return { failed: true }; }
  render() { return this.state.failed ? <p className="scene-fallback">3D preview is unavailable in this browser.</p> : this.props.children; }
}

export default function Scene({ rotation, mask }: { rotation: number; mask: boolean }) {
  return <SceneBoundary><Suspense fallback={<p>Loading study model…</p>}>
    <Canvas camera={{ position: [0, 0.8, 5.8], fov: 36 }} dpr={[1, 1.5]} frameloop="demand" aria-label="Abstract geometric study model, not an archaeological reconstruction">
      <ambientLight intensity={1.1} />
      <directionalLight position={[3, 4, 4]} intensity={3} color="#ffe2a3" />
      <directionalLight position={[-3, 1, 0]} intensity={2} color="#68afb6" />
      <group rotation={[0, rotation * Math.PI / 180, 0]} position={[0, -0.15, 0]}>
        <mesh position={[0, -1.2, 0]}><cylinderGeometry args={[1.0, 1.05, 0.15, 64]} /><meshStandardMaterial color="#304d4d" roughness={0.5} /></mesh>
        <mesh position={[0, -0.95, 0]}><boxGeometry args={[0.8, 0.4, 0.65]} /><meshStandardMaterial color="#1b3438" /></mesh>
        <mesh position={[0, mask ? -0.35 : -0.25, 0]} scale={mask ? [0.9, 0.6, 0.4] : [0.45, 1.1, 0.35]}>
          <sphereGeometry args={[1, 32, 32]} /><meshStandardMaterial color="#ba9656" metalness={0.7} roughness={0.3} />
        </mesh>
        <mesh position={[0, mask ? 0.5 : 0.9, 0]} scale={mask ? [0.52, 0.75, 0.35] : [0.3, 0.4, 0.3]}>
          <sphereGeometry args={[1, 32, 32]} /><meshStandardMaterial color="#d6b878" metalness={0.7} roughness={0.33} />
        </mesh>
        {mask && <mesh position={[0, 0.55, -0.2]} scale={[1, 1.1, 0.3]}>
          <coneGeometry args={[0.85, 1.9, 4]} /><meshStandardMaterial color="#335b62" metalness={0.5} roughness={0.45} />
        </mesh>}
      </group>
    </Canvas>
  </Suspense></SceneBoundary>;
}
