import type { MuseumAction } from './actions_gen';

// TypeScript types do not validate network input. Keep the runtime boundary strict.
export function validAction(value: unknown): value is MuseumAction {
  if (!value || typeof value !== 'object') return false;
  const v = value as Record<string, unknown>;
  const keys = Object.keys(v).sort().join(',');
  if (v.type === 'rotate') return keys === 'degrees,type' && typeof v.degrees === 'number'
    && Number.isFinite(v.degrees) && Math.abs(v.degrees) <= 360;
  if (v.type === 'return_to_idle') return keys === 'type';
  return v.type === 'show_artifact' && keys === 'artifact_id,type'
    && typeof v.artifact_id === 'string' && v.artifact_id.length > 0;
}
