import { Canvas, useThree } from '@react-three/fiber';
import { Component, useEffect, useRef, useState, type ReactNode } from 'react';
import { MathUtils, type Group } from 'three';
import Priest from './Priest';
import type { GuideMood } from './guideMotion';

class Boundary extends Component<{ children: ReactNode }, { failed: boolean }> {
  state = { failed: false };
  static getDerivedStateFromError() { return { failed: true }; }
  render() { return this.state.failed ? <div className="holo-fallback"><span>Kemet · 3D unavailable</span></div> : this.props.children; }
}
function ModelControls({ command, model }: { command: { action: string; id: number }; model: React.RefObject<Group | null> }) {
  const { gl } = useThree();
  useEffect(() => {
    const canvas = gl.domElement;
    let lastX: number | null = null;
    const down = (event: PointerEvent) => {
      if (event.button !== 0) return;
      lastX = event.clientX;
      canvas.setPointerCapture(event.pointerId);
    };
    const drag = (event: PointerEvent) => {
      if (lastX === null || !model.current) return;
      model.current.rotation.y += (event.clientX - lastX) * .008;
      lastX = event.clientX;
    };
    const up = (event: PointerEvent) => {
      lastX = null;
      if (canvas.hasPointerCapture(event.pointerId)) canvas.releasePointerCapture(event.pointerId);
    };
    const wheel = (event: WheelEvent) => {
      if (!model.current) return;
      event.preventDefault();
      const next = model.current.scale.x * (event.deltaY > 0 ? .92 : 1.08);
      model.current.scale.setScalar(MathUtils.clamp(next, .75, 1.4));
    };
    canvas.addEventListener('pointerdown', down);
    canvas.addEventListener('pointermove', drag);
    canvas.addEventListener('pointerup', up);
    canvas.addEventListener('pointercancel', up);
    canvas.addEventListener('wheel', wheel, { passive: false });
    return () => {
      canvas.removeEventListener('pointerdown', down);
      canvas.removeEventListener('pointermove', drag);
      canvas.removeEventListener('pointerup', up);
      canvas.removeEventListener('pointercancel', up);
      canvas.removeEventListener('wheel', wheel);
    };
  }, [gl, model]);
  useEffect(() => {
    if (!model.current || !command.id) return;
    if (command.action === 'reset') {
      model.current.rotation.y = 0;
      model.current.scale.setScalar(1);
    } else if (command.action === 'left' || command.action === 'right') {
      model.current.rotation.y += command.action === 'left' ? -.35 : .35;
    } else {
      const next = model.current.scale.x * (command.action === 'in' ? 1.15 : .85);
      model.current.scale.setScalar(MathUtils.clamp(next, .75, 1.4));
    }
  }, [command, model]);
  return null;
}
export default function Hologram({ level, mood, artifactId, reduced = false, ar = false }: {
  level: number; mood: GuideMood; artifactId: string; reduced?: boolean; ar?: boolean;
}) {
  const [command, setCommand] = useState({ action: '', id: 0 });
  const model = useRef<Group>(null);
  const move = (action: string) => setCommand(old => ({ action, id: old.id + 1 }));
  useEffect(() => { setCommand(old => ({ action: 'reset', id: old.id + 1 })); }, [artifactId]);
  return <div className="kemet-viewer" tabIndex={0}
    aria-label={ar ? 'نموذج كيمت. استخدم الأسهم للدوران، وزر Home لإعادة العرض.' : 'Kemet model. Arrow keys rotate, plus and minus zoom, Home resets.'}
    onKeyDown={event => {
      if (event.target !== event.currentTarget) return;
      const action = ({ ArrowLeft: 'left', ArrowRight: 'right', '+': 'in', '=': 'in', '-': 'out', Home: 'reset' } as Record<string, string>)[event.key];
      if (action) { event.preventDefault(); move(action); }
    }}>
    <Boundary><Canvas style={{ height: 'calc(100% - 78px)' }} camera={{ position: [0, .15, 5.2], fov: 43 }} dpr={[1, 1.5]}
      gl={{ alpha: true, antialias: true }} aria-label={ar ? 'نموذج كيمت التفاعلي' : 'Interactive Kemet model'}>
      <ambientLight intensity={1.6} /><directionalLight position={[2, 3, 4]} intensity={2.6} color="#ffe6ba" />
      <pointLight position={[-2, 1, -1]} intensity={15} color="#54dfd6" />
      <group ref={model} position={[0, -1.5, 0]}><Priest level={level} mood={mood} reduced={reduced} /></group>
      <ModelControls command={command} model={model} />
      <mesh position={[0, -1.65, 0]} rotation={[-Math.PI / 2, 0, 0]}><ringGeometry args={[.77, .8, 80]} /><meshBasicMaterial color="#dab96f" transparent opacity={.5} /></mesh>
    </Canvas></Boundary>
    <span className="guide-avatar-label">{ar ? 'كيمت · مرشدك' : 'Kemet · Your guide'}</span>
    <div className="model-controls" aria-label={ar ? 'التحكم في النموذج' : 'Model controls'}>
      <button onClick={() => move('reset')}>{ar ? 'إعادة العرض' : 'Reset view'}</button>
    </div>
    <span className="model-hint">{ar ? 'اسحب للدوران · مرّر للتكبير' : 'Drag to rotate · scroll to zoom'}</span>
  </div>;
}
