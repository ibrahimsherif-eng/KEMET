import { expect, test } from 'vitest';
import { advanceMotion, initialMotion } from './guideMotion';

test('silent speech does not drive the mouth or repeat a performance', () => {
  const state = initialMotion();
  for (let i = 0; i < 600; i++) {
    const pose = advanceMotion(state, 'speaking', 0, 1 / 60, false);
    expect(pose.mouth).toBe(0); expect(pose.pitch).toBe(0);
  }
});
test('speech follows audio, then settles when the guide stops', () => {
  const state = initialMotion();
  for (let i = 0; i < 60; i++) advanceMotion(state, 'speaking', .7, 1 / 60, false);
  expect(state.mouth).toBeGreaterThan(.5);
  let pose = advanceMotion(state, 'idle', 1, 1 / 60, false);
  for (let i = 0; i < 60; i++) pose = advanceMotion(state, 'idle', 1, 1 / 60, false);
  expect(pose.mouth).toBeLessThan(.001); expect(pose.pitch).toBe(0);
  expect(pose.tilt).toBe(0);
});
test('listening has an attentive pose; reduced motion disables gestures and blinks', () => {
  expect(advanceMotion(initialMotion(), 'listening', 0, .05, false).tilt).not.toBe(0);
  const state = initialMotion();
  for (let i = 0; i < 600; i++) {
    const pose = advanceMotion(state, 'speaking', .8, 1 / 60, true);
    expect(pose.pitch).toBe(0); expect(pose.tilt).toBe(0); expect(pose.blink).toBe(0);
  }
});
