import { afterEach, expect, test, vi } from 'vitest';
import { DeviceSpeech } from './deviceSpeech';

afterEach(() => { vi.unstubAllGlobals(); vi.useRealTimers(); });
test('device voice selects an available Arabic voice and resolves playback', async () => {
  let said: SpeechSynthesisUtterance;
  const voice = { name: 'Microsoft Hamed', lang: 'ar-SA', localService: true };
  vi.stubGlobal('SpeechSynthesisUtterance', class { constructor(public text: string) {} });
  vi.stubGlobal('window', { speechSynthesis: { getVoices: () => [voice], cancel: vi.fn(),
    speak: (utterance: SpeechSynthesisUtterance) => { said = utterance; } } });
  const device = new DeviceSpeech(); const playing = device.speak('أهلا', 'ar');
  expect(said!.voice).toEqual(voice);
  said!.onend?.({} as SpeechSynthesisEvent); await playing;
});
test('cancel settles playback and clears its watchdog', async () => {
  vi.useFakeTimers(); const cancel = vi.fn();
  vi.stubGlobal('SpeechSynthesisUtterance', class {});
  vi.stubGlobal('window', { speechSynthesis: { getVoices: () => [{ lang: "en-US", localService: true, name: "David" }], cancel, speak: vi.fn() } });
  const device = new DeviceSpeech(); const playing = device.speak('Hello', 'en');
  device.cancel(); await playing;
  expect(cancel).toHaveBeenCalled(); expect(vi.getTimerCount()).toBe(0);
});

test('remote voices never become an implicit fallback', async () => {
  const speak = vi.fn();
  vi.stubGlobal('SpeechSynthesisUtterance', class {});
  vi.stubGlobal('window', { speechSynthesis: {
    getVoices: () => [{ name: 'Online', lang: 'ar-SA', localService: false }],
    cancel: vi.fn(), speak,
  } });
  await expect(new DeviceSpeech().speak('أهلا', 'ar')).rejects.toThrow('Arabic device voice');
  expect(speak).not.toHaveBeenCalled();
});
