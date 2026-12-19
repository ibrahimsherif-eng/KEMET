export type GuideMood = 'idle' | 'listening' | 'thinking' | 'speaking';
export function initialMotion() {
  return { mouth: 0, nod: 0, cooldown: 0, blinkIn: 3.8, blinkTime: 0, count: 0, previous: 'idle' as GuideMood };
}
export function advanceMotion(state: ReturnType<typeof initialMotion>, mood: GuideMood,
  level: number, dt: number, reduced: boolean) {
  const speaking = mood === 'speaking';
  const loudness = speaking ? Math.max(0, Math.min(1, level)) : 0;
  state.mouth += (loudness * .85 - state.mouth) * (1 - Math.exp(-dt * (loudness > state.mouth ? 22 : 14)));
  state.cooldown = Math.max(0, state.cooldown - dt);
  if (state.previous !== mood) { state.nod = 0; state.cooldown = .25; }
  state.previous = mood;
  if (!reduced && speaking && loudness > .28 && state.cooldown === 0) {
    state.nod = 1;
    state.count++;
    state.cooldown = 1.7 + (state.count % 4) * .53;
  }
  state.nod = Math.max(0, state.nod - dt * 1.6);
  state.blinkIn -= dt;
  if (state.blinkIn <= 0) {
    state.blinkTime = .18;
    state.blinkIn = 3.1 + ((state.count++ * 7) % 11) * .31;
  }
  state.blinkTime = Math.max(0, state.blinkTime - dt);
  const blink = reduced ? 0 : Math.sin(Math.PI * state.blinkTime / .18);
  const nod = !reduced && speaking ? Math.sin(state.nod * Math.PI) * .07 : 0;
  return { mouth: state.mouth, blink,
    pitch: reduced ? 0 : nod + (mood === 'thinking' ? -.035 : 0),
    tilt: reduced ? 0 : mood === 'listening' ? -.065 : mood === 'thinking' ? .035 : 0 };
}
