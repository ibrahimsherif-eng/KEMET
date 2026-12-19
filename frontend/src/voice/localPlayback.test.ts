import { expect, test } from 'vitest';
import { playLocal, speechChunks } from './localPlayback';

const text = 'What is this object? مين الملك ده؟ '.repeat(13).trim();

test('local playback preserves bilingual text and order', async () => {
  const chunks = speechChunks(text);
  expect(chunks.every(chunk => chunk.length <= 160)).toBe(true);
  expect(chunks.join(' ')).toBe(text);
  const played: string[] = [];
  await playLocal(text, async chunk => new Blob([chunk]), async audio => {
    played.push(await audio.text());
  }, () => true);
  expect(played).toEqual(chunks);
});

test('stopping playback discards prefetched audio', async () => {
  let active = true, plays = 0;
  await playLocal(text, async chunk => new Blob([chunk]), async () => {
    plays++; active = false;
  }, () => active);
  expect(plays).toBe(1);
});
