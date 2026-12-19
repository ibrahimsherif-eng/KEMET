import { lazy, Suspense, useEffect, useState } from 'react';
import ArtifactGallery from './gallery/ArtifactGallery';
import type { Language } from './i18n';
import { hashForRoute, routeFromHash, type Page } from './routes';
import { initialLanguage, initialTheme, savePreference, type Theme } from './preferences';
const CollectionApp = lazy(() => import('./CollectionApp'));
const VoiceMuseum = lazy(() => import('./voice/VoiceMuseum'));
const ArtifactPage = lazy(() => import('./gallery/ArtifactPage'));

export default function App() {
  const [route, setRoute] = useState(() => routeFromHash(window.location.hash));
  const [language, setLanguage] = useState<Language>(initialLanguage);
  const [theme, setTheme] = useState<Theme>(initialTheme);

  useEffect(() => {
    const update = () => setRoute(routeFromHash(window.location.hash));
    window.addEventListener('popstate', update);
    window.addEventListener('hashchange', update);
    return () => {
      window.removeEventListener('popstate', update);
      window.removeEventListener('hashchange', update);
    };
  }, []);

  useEffect(() => {
    document.documentElement.lang = language;
    document.documentElement.dir = language === 'ar' ? 'rtl' : 'ltr';
    const url = new URL(window.location.href);
    if (language === 'ar') url.searchParams.set('lang', 'ar');
    else url.searchParams.delete('lang');
    window.history.replaceState(null, '', url);
    savePreference('kemet-language', language);
  }, [language]);

  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    document.documentElement.style.colorScheme = theme;
    document.querySelector('meta[name="theme-color"]')?.setAttribute('content', theme === 'dark' ? '#111c1b' : '#ede8dd');
    savePreference('kemet-theme', theme);
  }, [theme]);

  function navigate(page: Page, artifact: string | null = null) {
    window.history.pushState(null, '', hashForRoute(page, artifact));
    setRoute({ page, artifact });
    window.scrollTo({ top: 0 });
  }

  if (route.page === 'gallery') {
    return <ArtifactGallery language={language} onLanguage={setLanguage} theme={theme} onTheme={setTheme}
      onGuide={() => navigate('guide')}
      onSelect={id => navigate('artifact', id)} />;
  }

  if (route.page === 'artifact' && route.artifact) {
    return <Suspense fallback={<p className="page-loading">Loading artifact…</p>}>
      <ArtifactPage id={route.artifact} language={language} onLanguage={setLanguage}
        theme={theme} onTheme={setTheme} onBack={() => navigate('gallery')}
        onGuide={() => navigate('guide', route.artifact)} />
    </Suspense>;
  }

  if (route.page === 'study') {
    return <>
      <button className="return-voice" onClick={() => navigate('guide')}>
        {language === 'ar' ? 'المرشد الصوتي' : 'Voice guide'}
      </button>
      <Suspense fallback={<p>Loading…</p>}><CollectionApp language={language} onLanguage={setLanguage} theme={theme} onTheme={setTheme} /></Suspense>
    </>;
  }

  return <Suspense fallback={<p className="page-loading">Loading guide…</p>}>
    <VoiceMuseum key={route.artifact || 'guide'} language={language} onLanguage={setLanguage} theme={theme} onTheme={setTheme}
      selectedArtifact={route.artifact} onCollection={() => navigate('gallery')}
      onArtifact={id => navigate('artifact', id)} />
  </Suspense>;
}
