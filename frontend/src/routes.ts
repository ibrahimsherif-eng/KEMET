export type Page = 'guide' | 'gallery' | 'artifact' | 'study';
export type Route = { page: Page; artifact: string | null };

export function routeFromHash(hash: string): Route {
  const path = hash.replace(/^#/, '');
  if (path.startsWith('artifact/')) {
    try {
      const artifact = decodeURIComponent(path.slice(9));
      return artifact ? { page: 'artifact', artifact } : { page: 'gallery', artifact: null };
    } catch { return { page: 'gallery', artifact: null }; }
  }
  if (path === 'guide') return { page: 'guide', artifact: null };
  if (path.startsWith('guide/')) {
    try {
      const artifact = decodeURIComponent(path.slice(6));
      return artifact ? { page: 'guide', artifact } : { page: 'gallery', artifact: null };
    } catch { return { page: 'gallery', artifact: null }; }
  }
  return { page: path === 'study' ? 'study' : 'gallery', artifact: null };
}

export function hashForRoute(page: Page, artifact: string | null = null) {
  return (page === 'guide' || page === 'artifact') && artifact
    ? `#${page}/${encodeURIComponent(artifact)}` : `#${page}`;
}
