import { lazy, Suspense, useEffect, useRef, useState } from 'react';
import { BookOpen, Camera, Check, ChevronDown, Landmark, RotateCcw, RotateCw, Search, X } from 'lucide-react';
import { api, type Artifact, type Health } from './api';
import Chat from './components/Chat';
import Identify from './components/Identify';
import ThemeToggle from './components/ThemeToggle';
import type { Language } from './i18n';
import type { Theme } from './preferences';
import { validAction } from './three/actions';
import type { MuseumAction } from './three/actions_gen';
import './styles.css';
const Scene = lazy(() => import('./three/Scene'));

export default function App({ language, onLanguage, theme, onTheme }: {
  language: Language; onLanguage: (value: Language) => void;
  theme: Theme; onTheme: (value: Theme) => void;
}) {
  const [artifacts, setArtifacts] = useState<Artifact[]>([]);
  const [health, setHealth] = useState<Health | null>(null);
  const [selected, setSelected] = useState('collection-default');
  const [query, setQuery] = useState('');
  const [rotation, setRotation] = useState(0);
  const [studyView, setStudyView] = useState(false);
  const [identify, setIdentify] = useState(false);
  const [imageEvidence, setImageEvidence] = useState<'model_candidate' | 'visual_reference' | null>(null);
  const [error, setError] = useState('');
  const [about, setAbout] = useState(false);
  const [filter, setFilter] = useState<'all' | 'sourced'>('all');
  const identifyButton = useRef<HTMLButtonElement>(null);
  const collection = useRef<HTMLDivElement>(null);
  useEffect(() => {
    const controller = new AbortController();
    Promise.all([api<Artifact[]>('/artifacts', { signal: controller.signal }), api<Health>('/health', { signal: controller.signal })])
      .then(([list, status]) => { setArtifacts(list); setHealth(status); })
      .catch(e => { if (!controller.signal.aborted) setError(e.message); });
    return () => controller.abort();
  }, []);
  const artifact = artifacts.find(a => a.id === selected);
  const shown = artifacts.filter(a => (filter === 'all' || a.facts.length > 0) && `${a.name} ${a.name_ar}`.toLowerCase().includes(query.toLowerCase()));
  function choose(id: string) {
    setImageEvidence(null);
    setSelected(id); setRotation(0); setStudyView(false);
    document.querySelector('.workspace')?.scrollIntoView({ behavior: 'smooth', block: 'start' });
  }
  function execute(actions: MuseumAction[]) {
    for (const action of actions) {
      if (!validAction(action)) continue;
      if (action.type === 'rotate') { setStudyView(true); setRotation(old => old + action.degrees); }
      if (action.type === 'return_to_idle') setRotation(0);
      if (action.type === 'show_artifact' && artifacts.some(a => a.id === action.artifact_id)) choose(action.artifact_id);
    }
  }
  return <div className="study-app">
    <a href="#main" className="skip-link">Skip to main content</a>
    <header className="topbar"><a className="brand" href="/" aria-label="Kemet home"><Landmark size={29} strokeWidth={1.4} /><span>KEMET<small>Egyptian heritage guide</small></span></a>
      <nav aria-label="Main navigation"><button className="nav-active" onClick={() => collection.current?.scrollIntoView({ behavior: 'smooth' })}>Explore collection</button><button onClick={() => setAbout(!about)}>About the project</button></nav>
      <div className="study-preferences"><label className="language-select"><span className="sr-only">Answer language</span><select value={language} onChange={e => onLanguage(e.target.value as Language)}><option value="en">English</option><option value="ar">العربية</option></select><ChevronDown size={14} /></label><ThemeToggle theme={theme} language={language} onChange={onTheme} /></div>
    </header>
    {about && <aside className="about-banner"><BookOpen size={20} /><p>An independent Egyptian heritage research project. Catalog labels come from the GEM dataset; sourced historical records link to the museum. The 3D forms are illustrations, not scans. Not an official museum application.</p><button className="icon-button" aria-label="Close about" onClick={() => setAbout(false)}><X size={18} /></button></aside>}
    <main id="main">
      <section className="intro"><div><span className="eyebrow">Study view</span><h1>Study an artifact</h1><p>Compare a catalog reference photo with an illustrative model, then ask about the available record.</p></div><button ref={identifyButton} className="primary-button" onClick={() => setIdentify(true)}><Camera size={19} />Identify an artifact</button></section>
      {error && <div className="error" role="alert">Could not connect to the guide: {error} <button onClick={() => window.location.reload()}>Retry</button></div>}
      {!artifact && !error && <div className="loading" role="status">Opening the collection…</div>}
      {artifact && <div className="workspace">
        <section className="artifact-panel" aria-label="Selected artifact">
          <div className="artifact-toolbar"><span className="eyebrow">Selected object</span><span className="pill">{artifact.facts.length ? <><Check size={12} />Sourced record</> : 'Research pending'}</span></div>
          <div className="artifact-title"><h2 dir="auto">{language === 'ar' && artifact.name_ar ? artifact.name_ar : artifact.name}</h2><p>{artifact.museum_id ?? 'GEM dataset catalog'}<span> / </span>{artifact.facts.find(f => f.topic === 'period')?.text ?? 'Historical details awaiting verification'}</p></div>
          <div className="scene"><div className="scene-halo" />{!studyView && artifact.preview_url ? <img className="artifact-photo" src={artifact.preview_url} alt={`Dataset reference labeled ${artifact.name}`} /> : <Suspense fallback={<p className="scene-fallback">Preparing the study model…</p>}><Scene rotation={rotation} mask={artifact.id.includes('mask')} /></Suspense>}<span className="scene-label">{!studyView && artifact.preview_url ? 'Dataset reference photo · GEM v1' : 'Illustrative study model · not a scan'}</span></div>
          <div className="viewer-controls"><button className="view-toggle" onClick={() => setStudyView(v => !v)}>{studyView ? 'Reference photo' : '3D study view'}</button><div><button aria-label="Rotate left" onClick={() => { setStudyView(true); setRotation(r => r - 45); }}><RotateCcw size={17} /></button><button aria-label="Reset view" onClick={() => setRotation(0)}>Reset</button><button aria-label="Rotate right" onClick={() => { setStudyView(true); setRotation(r => r + 45); }}><RotateCw size={17} /></button></div></div>
          <div className="artifact-note"><BookOpen size={17} /><p>{artifact.facts.find(f => f.topic === 'overview')?.[language === 'ar' ? 'text_ar' : 'text'] ?? 'This label is part of the recognition catalog. A verified museum record will be added after its identity is confirmed.'}</p></div>
        </section>
        <Chat key={`${artifact.id}-${language}`} artifact={artifact} language={language}
          imageEvidence={imageEvidence} onActions={execute} />
      </div>}
      <section className="collection" ref={collection} aria-labelledby="collection-title"><div className="collection-heading"><div><span className="eyebrow">Continue exploring</span><h2 id="collection-title">The collection <span>{artifacts.length}</span></h2></div><div className="collection-tools"><label className="search"><Search size={17} /><input value={query} onChange={e => setQuery(e.target.value)} placeholder="Find an artifact…" aria-label="Search collection" /></label><button className={filter === 'sourced' ? 'filter active' : 'filter'} onClick={() => setFilter(f => f === 'all' ? 'sourced' : 'all')} aria-pressed={filter === 'sourced'}>Sourced only</button></div></div>
        <div className="artifact-grid">{shown.map(a => <button className={`artifact-card ${a.id === selected ? 'selected' : ''}`} key={a.id} onClick={() => choose(a.id)} aria-pressed={a.id === selected}>
          <div className="card-art">{a.preview_url ? <img src={a.preview_url} loading="lazy" alt="" /> : <Landmark size={42} strokeWidth={0.8} />}<span>{a.facts.length ? 'Sourced' : 'Catalog'}</span></div><div className="card-copy"><h3>{a.name}</h3><p>{a.museum_id ?? 'Identity review pending'}</p>{a.id === selected && <Check className="card-check" size={17} />}</div></button>)}</div>
        {shown.length === 0 && <p className="empty">No artifacts match your search. Try a different name.</p>}
      </section>
      <footer><span><Landmark size={16} />KEMET · An independent heritage project</span><span>{health?.sourced_artifacts ?? 0} sourced records · Recognition {health?.recognition === 'ready' ? 'ready' : health?.recognition === 'configured' ? 'configured' : 'awaiting trained model'}</span></footer>
    </main>
    {identify && <Identify artifacts={artifacts} onSelect={(id, evidence) => {
      choose(id); setImageEvidence(evidence ?? null);
    }} onClose={() => { setIdentify(false); identifyButton.current?.focus(); }} />}
  </div>;
}
