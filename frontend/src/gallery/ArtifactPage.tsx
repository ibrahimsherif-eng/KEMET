import { useEffect, useState } from 'react';
import { ArrowLeft, ArrowRight, ExternalLink, Landmark } from 'lucide-react';
import { api, type ArtifactDetail } from '../api';
import ThemeToggle from '../components/ThemeToggle';
import { artifactName, t, type Language } from '../i18n';
import type { Theme } from '../preferences';
import './artifact-page.css';

const topics: Record<string, { en: string; ar: string }> = {
  overview: { en: 'Overview', ar: 'نبذة' },
  material: { en: 'Materials', ar: 'المواد' },
  period: { en: 'Period', ar: 'العصر' },
  symbolism: { en: 'Symbolism', ar: 'الرموز' },
  iconography: { en: 'Details', ar: 'التفاصيل' },
  inscription: { en: 'Inscription', ar: 'النقش' },
};

export default function ArtifactPage({ id, language, onLanguage, theme, onTheme, onBack, onGuide }: {
  id: string; language: Language; onLanguage: (value: Language) => void;
  theme: Theme; onTheme: (value: Theme) => void; onBack: () => void; onGuide: () => void;
}) {
  const [record, setRecord] = useState<ArtifactDetail | null>(null);
  const [status, setStatus] = useState<'loading' | 'ready' | 'error'>('loading');
  const [imageFailed, setImageFailed] = useState(false);
  const ar = language === 'ar';
  const copy = t(language);
  useEffect(() => {
    const controller = new AbortController();
    setRecord(null); setStatus('loading'); setImageFailed(false);
    api<ArtifactDetail>(`/artifacts/${encodeURIComponent(id)}`, { signal: controller.signal })
      .then(data => { setRecord(data); setStatus('ready'); })
      .catch(() => { if (!controller.signal.aborted) setStatus('error'); });
    return () => controller.abort();
  }, [id]);
  const title = record ? artifactName(record, language) : '';
  const hasFacts = Boolean(record?.facts.length);
  return <div className="artifact-page" dir={ar ? 'rtl' : 'ltr'} lang={language}>
    <a className="skip-link" href="#artifact-main">{ar ? 'انتقل إلى تفاصيل القطعة' : 'Skip to artifact'}</a>
    <header className="artifact-page-header">
      <button className="artifact-page-brand" onClick={onBack} aria-label={ar ? 'العودة إلى المجموعة' : 'Back to collection'}>KEMET</button>
      <nav aria-label={ar ? 'التنقل' : 'Navigation'}>
        <button onClick={onBack}>{copy.collection}</button>
        <button onClick={() => onLanguage(ar ? 'en' : 'ar')}>{ar ? 'English' : 'العربية'}</button>
        <ThemeToggle theme={theme} language={language} onChange={onTheme} />
      </nav>
    </header>
    <main id="artifact-main" className="artifact-page-main">
      <button className="artifact-back" onClick={onBack}>{ar ? <ArrowRight size={17} /> : <ArrowLeft size={17} />}{ar ? 'العودة إلى المجموعة' : 'Back to collection'}</button>
      {status === 'loading' && <p role="status" className="artifact-page-status">{copy.loading}</p>}
      {status === 'error' && <div className="artifact-page-status" role="alert"><p>{ar ? 'تعذر تحميل سجل القطعة.' : 'Could not load this artifact record.'}</p><button onClick={onBack}>{copy.collection}</button></div>}
      {record && status === 'ready' && <>
        <div className="artifact-page-intro">
          <div className="artifact-page-title"><span className="artifact-page-kicker">{copy.collection} / {copy.categories[record.category as keyof typeof copy.categories] || copy.categories.other}</span>
            <h1 dir="auto">{title}</h1>
            <p className="artifact-page-id">{record.museum_id || (ar ? 'فئة في بيانات التدريب' : 'Dataset catalog label')}</p>
            <span className={`artifact-page-badge ${hasFacts ? 'sourced' : ''}`}>{hasFacts ? copy.facts : copy.unavailable}</span>
            <p className="artifact-page-summary">{hasFacts
              ? (ar ? 'المعلومات أدناه مسجلة بمصدر لكل حقيقة. افتح المصدر للتحقق من التفاصيل.' : 'Every historical detail below has a registered source. Open the source to review it.')
              : (ar ? 'هذا الاسم من فهرس بيانات التدريب. لم تُراجع هوية القطعة وتفاصيلها التاريخية بعد.' : 'This name comes from the training dataset. The object’s identity and historical details have not yet been verified.')}</p>
            <button className="artifact-page-cta" onClick={onGuide}>{ar ? 'اسأل المرشد عن القطعة' : 'Ask the guide about this artifact'}{ar ? <ArrowLeft size={18} /> : <ArrowRight size={18} />}</button>
          </div>
          <figure className="artifact-page-image">
            {record.preview_url && !imageFailed ? <img src={record.preview_url} alt={ar ? `صورة مرجعية لفئة ${title}` : `Reference image for the ${title} catalog label`} onError={() => setImageFailed(true)} /> : <Landmark size={76} aria-hidden="true" />}
            <figcaption>{copy.image}</figcaption>
          </figure>
        </div>
        <section className="artifact-page-record" aria-labelledby="artifact-record-title">
          <div className="artifact-page-record-heading"><h2 id="artifact-record-title">{hasFacts ? copy.facts : copy.unavailable}</h2><span>{record.facts.length} {ar ? 'معلومات' : record.facts.length === 1 ? 'fact' : 'facts'}</span></div>
          {hasFacts ? <div className="artifact-facts">{record.facts.map((fact, index) => {
            const source = record.sources[fact.source_id];
            return <article className="artifact-fact" key={`${fact.topic}-${index}`}>
              <span className="artifact-fact-number">{String(index + 1).padStart(2, '0')}</span>
              <div><h3>{topics[fact.topic]?.[language] || fact.topic}</h3><p>{ar ? fact.text_ar || fact.text : fact.text}</p>
                {source && <a href={source.url} target="_blank" rel="noreferrer">{source.publisher} · {source.title}<ExternalLink size={14} aria-hidden="true" /></a>}</div>
            </article>;
          })}</div> : <p className="artifact-page-pending">{copy.pending} {record.has_subject && (ar
            ? 'اسأل المرشد «من هذا؟» لمعرفة المزيد عن الاسم الوارد في الفهرس.'
            : 'Ask the guide “Who is this?” for sourced background on the name in the catalog.')}</p>}
        </section>
      </>}
    </main>
  </div>;
}
