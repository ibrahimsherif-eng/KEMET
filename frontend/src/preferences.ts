import type { Language } from './i18n';

export type Theme = 'dark' | 'light';

function saved(key: string) {
  try { return window.localStorage.getItem(key); } catch { return null; }
}

export function initialLanguage(): Language {
  const query = new URLSearchParams(window.location.search).get('lang');
  if (query === 'ar' || query === 'en') return query;
  return saved('kemet-language') === 'ar' ? 'ar' : 'en';
}

export function initialTheme(): Theme {
  return saved('kemet-theme') === 'light' ? 'light' : 'dark';
}

export function savePreference(key: 'kemet-language' | 'kemet-theme', value: string) {
  try { window.localStorage.setItem(key, value); } catch { /* Storage may be disabled. */ }
}
