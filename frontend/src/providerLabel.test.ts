import { expect, test } from 'vitest';
import { providerLabel } from './providerLabel';

test('reports the actual upstream failure separately from context errors', () => {
  expect(providerLabel({ provider: 'local', provider_status: 'http_503' }, false)).toContain('503');
  expect(providerLabel({ provider: 'local', provider_status: 'retrieval' }, true)).not.toContain('Gemini');
});

test('generated text is clearly distinguished from sourced answers', () => {
  const reply = { provider: 'gemini', provider_status: 'requested', answer_scope: 'generated' } as const;
  expect(providerLabel(reply, false)).toBe('Gemini · AI-generated');
  expect(providerLabel(reply, true)).toContain('مولّدة');
});

test('distinguishes provider lookup from local fallback and cache', () => {
  const local = { provider: 'local' };
  expect(providerLabel({ ...local, provider_status: 'requested', fallback_reason: 'no_match' }, false))
    .toContain('Gemini found no match');
  expect(providerLabel({ ...local, provider_status: 'cooldown', retry_after: 30 }, false))
    .toContain('Retry in 30s');
  expect(providerLabel({ ...local, provider_status: 'local_only' }, true)).toBe('السجل المحلي');
  expect(providerLabel({ provider: 'gemini', provider_status: 'cached' }, false)).toContain('cached');
});

test('labels background and catalog answers separately from verified object facts', () => {
  const lookup = { provider: 'local', provider_status: 'requested' };
  expect(providerLabel({ ...lookup, answer_scope: 'catalog' }, false)).toBe('Catalog label');
  expect(providerLabel({ ...lookup, answer_scope: 'subject' }, false)).toBe('Sourced background');
  expect(providerLabel({ ...lookup, answer_scope: 'subject', provider: 'gemini' }, false))
    .toBe('Gemini · Sourced background');
});
