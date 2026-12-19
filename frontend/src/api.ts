export type Fact = { topic: string; text: string; text_ar: string; source_id: string };
export type Artifact = { has_subject?: boolean; id: string; name: string; name_ar: string; museum_id: string | null; facts: Fact[]; preview_url?: string | null; category: string; description: string | null; description_ar: string | null; period: string | null; period_ar: string | null; inscription: string | null; inscription_ar: string | null };
export type Source = { title: string; publisher: string; url: string };
export type ArtifactDetail = Artifact & { sources: Record<string, Source> };
export type Health = { recognition: string; artifacts: number; sourced_artifacts: number };
export type Detection = { artifact_id: string; confidence: number; box: number[] };
export type VisualReference = { artifact_id: string; distance: number; evidence: string; warning: string };
export type RecognitionResult = { status: 'model_candidates' | 'visual_references' | 'insufficient_evidence';
  predictions: Detection[]; candidates: (Detection & { category: string; name: string; name_ar: string;
    evidence: string; warning: string; facts: Fact[]; sources: Source[] })[];
  similar: VisualReference[]; category: string | null; note: string;
  explanation: { ar: { text: string }; en: { text: string } };
  analysis: { width: number; height: number; brightness: number; contrast: number;
    sharpness: number; saturation: number; edge_density: number; dominant_rgb: number[][];
    operations: string[]; limitations: string[] };
  stages: { original: string; enhanced: string; processed: string } };
import type { MuseumAction } from './three/actions_gen';
export type ProviderInfo = {
  answer_scope?: 'generated' | 'subject' | 'catalog' | null; provider: string; provider_status?: string; fallback_reason?: string | null;
  retry_after?: number | null;
};
export type Reply = ProviderInfo & { answer: string; grounded: boolean; citations: Source[]; actions: MuseumAction[] };

export async function api<T>(path: string, options?: RequestInit): Promise<T> {
  const timeout = AbortSignal.timeout(60000);
  const signal = options?.signal ? AbortSignal.any([options.signal, timeout]) : timeout;
  let response: Response;
  try {
    response = await fetch(`/api${path}`, { ...options, signal });
  } catch (error) {
    if (options?.signal?.aborted) throw error;
    if (timeout.aborted) throw new Error('The request took too long. Please try again.');
    throw new Error('Cannot reach Kemet. Keep the START window open and check that the local server is running.');
  }
  if (!response.ok) {
    const body = await response.json().catch(() => ({}));
    throw new Error(typeof body.detail === 'string' ? body.detail : `Request failed (${response.status}).`);
  }
  return response.json();
}
