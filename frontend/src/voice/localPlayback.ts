/** Keep CPU synthesis bounded while preserving sentence and word boundaries. */
export function speechChunks(text: string): string[] {
  const chunks: string[] = [];
  let rest = text.trim();
  while (rest.length > 160) {
    const prefix = rest.slice(0, 160);
    const sentences = [...prefix.matchAll(/[.!?؟](?=\s)/gu)];
    const end = sentences.at(-1)?.index ?? -1;
    const boundary = end >= 40 ? end + 1 : prefix.search(/\s+\S*$/u);
    if (boundary < 1) break;
    chunks.push(rest.slice(0, boundary));
    rest = rest.slice(boundary).trimStart();
  }
  if (rest) chunks.push(rest);
  return chunks;
}

export async function playLocal(text: string, synthesize: (chunk: string) => Promise<Blob>,
  play: (audio: Blob) => Promise<void>, active: () => boolean) {
  const chunks = speechChunks(text);
  if (!chunks.length || !active()) return;
  let audio = await synthesize(chunks[0]);
  for (const next of chunks.slice(1)) {
    if (!active()) return;
    const [, prepared] = await Promise.all([play(audio), synthesize(next)]);
    audio = prepared;
  }
  if (active()) await play(audio);
}
