import { afterEach, beforeEach, expect, test, vi } from 'vitest';
import { VoiceEngine } from './engine';

let amplitude = 0;
let latestContext: Context;
const stopTrack = vi.fn();
const stream = { getTracks: () => [{ stop: stopTrack }] };
const connect = vi.fn(), disconnect = vi.fn();
let playback: { onended: (() => void) | null; start: () => void; stop: () => void };
class Context {
  constructor() { latestContext = this; }
  state = 'running'; destination = {};
  resume = vi.fn(async () => {});
  close = vi.fn(async () => { this.state = 'closed'; });
  decodeAudioData = vi.fn(async () => ({}));
  createMediaStreamSource = () => ({ connect, disconnect });
  createAnalyser = () => ({ fftSize: 256, connect, disconnect,
    getFloatTimeDomainData: (data: Float32Array) => data.fill(amplitude) });
  createBufferSource = () => {
    playback = { onended: null, start: vi.fn(), stop: () => playback.onended?.() };
    return { ...playback, connect, disconnect, set onended(fn: () => void) { playback.onended = fn; } };
  };
}
class Recorder {
  static isTypeSupported = () => true;
  state = 'inactive'; onstop: (() => void) | null = null;
  ondataavailable: ((event: { data: Blob }) => void) | null = null;
  start() { this.state = 'recording'; }
  stop() { this.state = 'inactive'; this.ondataavailable?.({ data: new Blob(['audio']) }); this.onstop?.(); }
}
beforeEach(() => {
  vi.useFakeTimers(); vi.clearAllMocks(); amplitude = 0;
  vi.stubGlobal('AudioContext', Context); vi.stubGlobal('MediaRecorder', Recorder);
  vi.stubGlobal('window', { MediaRecorder: Recorder });
  vi.stubGlobal('navigator', { mediaDevices: { getUserMedia: vi.fn(async () => stream) } });
});
afterEach(() => { vi.useRealTimers(); vi.unstubAllGlobals(); });

test('preview plays without asking for microphone permission and can be stopped', async () => {
  const engine = new VoiceEngine(vi.fn()); await engine.openPlayback();
  expect(navigator.mediaDevices.getUserMedia).not.toHaveBeenCalled();
  const playing = engine.play(new Blob(['wav']));
  await vi.advanceTimersByTimeAsync(120);
  expect(playback.start).toHaveBeenCalledOnce();
  engine.close(); await playing;
  expect(latestContext.close).toHaveBeenCalledOnce();
});

test('stop during pending permission releases late microphone tracks', async () => {
  let grant!: (value: typeof stream) => void;
  vi.stubGlobal('navigator', { mediaDevices: { getUserMedia: () => new Promise(resolve => { grant = resolve; }) } });
  const engine = new VoiceEngine(vi.fn());
  const opening = engine.open(); await Promise.resolve(); engine.close(); grant(stream); await opening;
  expect(stopTrack).toHaveBeenCalledOnce();
  expect(await engine.listen()).toBeNull();
});

test('denied microphone permission closes the audio context', async () => {
  vi.stubGlobal('navigator', { mediaDevices: { getUserMedia: vi.fn(async () => { throw new Error('denied'); }) } });
  const engine = new VoiceEngine(vi.fn());
  await expect(engine.open()).rejects.toThrow('denied');
  expect(latestContext.close).toHaveBeenCalledOnce();
});

test('stop while playback resumes cannot start late audio', async () => {
  const engine = new VoiceEngine(vi.fn()); await engine.openPlayback();
  let resume!: () => void;
  latestContext.resume.mockImplementationOnce(() => new Promise<void>(resolve => { resume = resolve; }));
  const create = vi.spyOn(latestContext, 'createBufferSource');
  const playing = engine.play(new Blob(['wav']));
  await vi.advanceTimersByTimeAsync(0);
  engine.close(); resume(); await playing;
  expect(create).not.toHaveBeenCalled();
});

test('silence returns no recording and speech ends after its trailing silence', async () => {
  const engine = new VoiceEngine(vi.fn()); await engine.open();
  const silent = engine.listen(); await vi.advanceTimersByTimeAsync(15200);
  expect(await silent).toBeNull();
  amplitude = 0.1; const spoken = engine.listen(); await vi.advanceTimersByTimeAsync(400);
  amplitude = 0; await vi.advanceTimersByTimeAsync(1800);
  expect((await spoken)?.size).toBeGreaterThan(0); engine.close();
});

test('quiet speech survives a pause and isolated clicks do not start a turn', async () => {
  const engine = new VoiceEngine(vi.fn()); await engine.open();
  const spoken = engine.listen();
  const done = vi.fn(); void spoken.then(done);
  for (let i = 0; i < 3; i++) {
    amplitude = 0.1; await vi.advanceTimersByTimeAsync(80);
    amplitude = 0.001; await vi.advanceTimersByTimeAsync(800);
  }
  amplitude = 0.01; await vi.advanceTimersByTimeAsync(400);
  amplitude = 0.001; await vi.advanceTimersByTimeAsync(1440);
  expect(done).not.toHaveBeenCalled();
  amplitude = 0.01; await vi.advanceTimersByTimeAsync(400);
  amplitude = 0.001; await vi.advanceTimersByTimeAsync(1800);
  expect((await spoken)?.size).toBeGreaterThan(0); engine.close();
});

test('mouth envelope comes from audio playback and stop resolves pending playback', async () => {
  const level = vi.fn(); const engine = new VoiceEngine(level); await engine.open();
  amplitude = 0.1; const playing = engine.play(new Blob(['wav']));
  await vi.advanceTimersByTimeAsync(120);
  expect(level).toHaveBeenCalledWith(expect.closeTo(0.6));
  engine.close(); await playing;
  expect(level).toHaveBeenLastCalledWith(0); expect(stopTrack).toHaveBeenCalledOnce();
});
