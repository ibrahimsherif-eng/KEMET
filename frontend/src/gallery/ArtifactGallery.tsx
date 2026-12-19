import { useEffect, useMemo, useState } from 'react';
import { ArrowLeft, ArrowRight, Landmark, Search } from 'lucide-react';
import { api, type Artifact } from '../api';
import { artifactDescription, artifactName, t, type Language } from '../i18n';
import ThemeToggle from '../components/ThemeToggle';
import type { Theme } from '../preferences';
import './gallery.css';
import './gallery-cards.css';

function savedFilters() {
  const params = new URLSearchParams(window.location.search);
  return {
    query: params.get('q') ?? '',
    category: params.get('category') ?? 'all',
    sourced: params.get('sourced') !== '0',
    sort: params.get('sort') === 'category' ? 'category' as const : 'name' as const,
  };
}

function CatalogPhoto({ artifact, featured = false }: { artifact: Artifact; featured?: boolean }) {
  const [failed, setFailed] = useState(false);
  if (!artifact.preview_url || failed) return <Landmark size={featured ? 72 : 52} aria-hidden="true" />;
  return <img src={artifact.preview_url} alt="" loading={featured ? 'eager' : 'lazy'}
    fetchPriority={featured ? 'high' : 'auto'} onError={() => setFailed(true)} />;
}

export default function ArtifactGallery({ language, onLanguage, theme, onTheme, onSelect, onGuide }: {
  language: Language; onLanguage: (value: Language) => void;
  theme: Theme; onTheme: (value: Theme) => void;
  onSelect: (id: string) => void; onGuide: () => void;
}) {
  const [artifacts, setArtifacts] = useState<Artifact[]>([]);
  const [filters] = useState(savedFilters);
  const [query, setQuery] = useState(filters.query);
  const [category, setCategory] = useState(filters.category);
  const [sourced, setSourced] = useState(filters.sourced);
  const [sort, setSort] = useState<'name' | 'category'>(filters.sort);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(false);
  const copy = t(language);
  useEffect(() => {
    const url = new URL(window.location.href);
    for (const [key, value] of [
      ['q', query.trim()], ['category', category === 'all' ? '' : category],
      ['sourced', sourced ? '' : '0'], ['sort', sort === 'name' ? '' : sort],
    ]) {
      if (value) url.searchParams.set(key, value);
      else url.searchParams.delete(key);
    }
    window.history.replaceState(null, '', url);
  }, [query, category, sourced, sort]);
  useEffect(() => {
    const controller = new AbortController();
    api<Artifact[]>('/artifacts', { signal: controller.signal })
      .then(list => { setArtifacts(list); setLoading(false); })
      .catch(() => { if (!controller.signal.aborted) { setError(true); setLoading(false); } });
    return () => controller.abort();
  }, []);
  const categories = useMemo(() => [...new Set(artifacts.map(a => a.category))].sort(), [artifacts]);
  const sourcedCount = artifacts.filter(a => a.facts.length > 0).length;
  const shown = useMemo(() => artifacts.filter(a => {
    const haystack = [a.name, a.name_ar, a.description, a.description_ar, a.museum_id]
      .filter(Boolean).join(' ').toLocaleLowerCase();
    return (category === 'all' || a.category === category) && (!sourced || a.facts.length > 0)
      && haystack.includes(query.trim().toLocaleLowerCase());
  }).sort((a, b) => sort === 'category'
    ? a.category.localeCompare(b.category) || artifactName(a, language).localeCompare(artifactName(b, language), language)
    : artifactName(a, language).localeCompare(artifactName(b, language), language)),
  [artifacts, category, sourced, query, sort, language]);
  const featured = artifacts.find(a => a.id === 'collection-default' && a.preview_url)
    ?? artifacts.find(a => a.facts.length > 0 && a.preview_url) ?? artifacts[0];
  return <div className="gallery-app" dir={language === 'ar' ? 'rtl' : 'ltr'} lang={language}>
    <a className="skip-link" href="#gallery-main">{language === 'ar' ? 'انتقل إلى المجموعة' : 'Skip to collection'}</a>
    <header className="gallery-header"><a className="gallery-brand" href="#gallery-main"><span>KEMET</span><small>{language === 'ar' ? 'دليل التراث المصري' : 'Egyptian heritage guide'}</small></a>
      <nav aria-label={language === 'ar' ? 'التنقل' : 'Navigation'}>
        <a className="active" href="#collection">{copy.collection}</a>
        <button onClick={onGuide}>{copy.guide}</button>
        <button onClick={() => onLanguage(language === 'ar' ? 'en' : 'ar')}>{language === 'ar' ? 'English' : 'العربية'}</button>
        <ThemeToggle theme={theme} language={language} onChange={onTheme} />
      </nav></header>
    <main className="gallery-main" id="gallery-main"><div className={`gallery-hero ${!loading && !featured ? 'gallery-hero-empty' : ''}`}><div className="gallery-hero-copy"><span className="gallery-kicker">KEMET <i aria-hidden="true" /> {copy.collection}</span>
      <h1>{copy.intro}</h1><p>{copy.subtitle}</p>
      <button className="gallery-hero-action" onClick={() => document.getElementById('collection')?.scrollIntoView({ behavior: 'smooth' })}>{copy.explore} <ArrowRight className="gallery-directional" size={18} /></button></div>
      {featured && <button className="gallery-feature" onClick={() => onSelect(featured.id)} aria-label={`${copy.choose}: ${artifactName(featured, language)}`}>
        <span className="gallery-feature-image"><CatalogPhoto key={featured.id} artifact={featured} featured /></span>
        <span className="gallery-feature-caption"><span>{copy.image}</span><strong dir="auto">{artifactName(featured, language)}</strong><ArrowRight className="gallery-directional" size={18} /></span>
      </button>}
      {loading && <div className="gallery-feature gallery-feature-loading" role="status">{copy.loading}</div>}</div>
      <section className="gallery-results" id="collection" aria-labelledby="collection-title">
      <div className="gallery-section-head"><div><h2 id="collection-title">{sourced ? copy.curated : copy.researchCatalog}</h2>
        <p>{sourced ? copy.curatedNote : copy.catalogNote}</p></div>
        {!loading && !error && <div className="gallery-section-actions">
          <span aria-live="polite">{shown.length} {shown.length === 1 ? copy.recordSingular : copy.records}</span>
          <button className="gallery-view-switch" onClick={() => setSourced(value => !value)}>
            {sourced ? `${copy.showCatalog} · ${artifacts.length}` : `${copy.showCurated} · ${sourcedCount}`}
            {language === 'ar' ? <ArrowLeft size={16} /> : <ArrowRight size={16} />}</button>
        </div>}</div>
      <div className="gallery-tools">
        <label className="gallery-search"><Search size={18} /><span className="sr-only">{copy.searchButton}</span>
          <input type="search" value={query} onChange={e => setQuery(e.target.value)} placeholder={copy.search} aria-label={copy.search} /></label>
        <label className="gallery-control"><span className="sr-only">{copy.all}</span><select value={category} onChange={e => setCategory(e.target.value)}>
          <option value="all">{copy.all}</option>{categories.map(item => <option key={item} value={item}>{copy.categories[item as keyof typeof copy.categories]}</option>)}</select></label>
        <label className="gallery-control"><span className="sr-only">{copy.sort}</span><select value={sort} onChange={e => setSort(e.target.value as 'name' | 'category')}>
          <option value="name">{copy.sort}: {copy.nameSort}</option><option value="category">{copy.sort}: {copy.categorySort}</option></select></label>
      </div>
      {error && <p className="gallery-error" role="alert">{copy.error} <button onClick={() => window.location.reload()}>{copy.retry}</button></p>}
      {loading && <p className="gallery-loading" role="status">{copy.loading}</p>}
      {!loading && !error && shown.length === 0 && <div className="gallery-empty"><p>{copy.empty}</p>
        <button onClick={() => { setQuery(''); setCategory('all'); setSourced(false); setSort('name'); }}>{copy.clearFilters}</button></div>}
      <div className="gallery-grid">{shown.map((a, i) => <article className="gallery-card" key={a.id}>
        <button className="gallery-art" onClick={() => onSelect(a.id)} aria-label={`${copy.choose}: ${artifactName(a, language)}`}>
          <CatalogPhoto artifact={a} />
          <span className="gallery-card-index" aria-hidden="true">{String(i + 1).padStart(2, '0')} / {String(shown.length).padStart(2, '0')}</span></button>
        <div className="gallery-card-body"><div className="gallery-card-meta"><span className="gallery-tag">{copy.categories[a.category as keyof typeof copy.categories] || copy.categories.other}</span><span className="gallery-source-label">{a.facts.length ? copy.sourcedLabel : copy.datasetLabel}</span></div>
          <h3 dir="auto">{artifactName(a, language)}</h3>
          {!a.name_ar && language === 'ar' && <small>{copy.catalogName}</small>}
          <p className={a.facts.length ? '' : 'gallery-pending'}>{artifactDescription(a, language) || copy.pending}</p>
          {a.period && <p className="gallery-period">{language === 'ar' ? a.period_ar || a.period : a.period}</p>}
          {a.inscription && <p className="gallery-period">{copy.inscription}: {language === 'ar' ? a.inscription_ar || a.inscription : a.inscription}</p>}
          <button className="gallery-select" onClick={() => onSelect(a.id)}>{copy.choose} {language === 'ar' ? <ArrowLeft size={16} /> : <ArrowRight size={16} />}</button>
        </div></article>)}</div>
      </section>
    </main>
  </div>;
}
