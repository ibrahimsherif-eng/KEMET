import { useEffect, useRef, useState } from 'react';
import { Camera, Upload, X } from 'lucide-react';
import { api, type Artifact, type RecognitionResult } from '../api';
import { artifactName, t, type Language } from '../i18n';
import './identify.css';

export default function Identify({ artifacts, onSelect, onClose, language = 'en' }: {
  artifacts: Artifact[]; onSelect: (id: string, evidence?: 'model_candidate' | 'visual_reference') => void; onClose: () => void; language?: Language;
}) {
  const [file, setFile] = useState<File | null>(null);
  const [preview, setPreview] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [results, setResults] = useState<RecognitionResult | null>(null);
  const ar = language === 'ar';
  const input = useRef<HTMLInputElement>(null);
  const close = useRef<HTMLButtonElement>(null);
  const controller = useRef<AbortController | null>(null);
  useEffect(() => {
    const previous = document.activeElement as HTMLElement | null;
    close.current?.focus();
    return () => { controller.current?.abort(); previous?.focus(); };
  }, []);
  useEffect(() => {
    if (!file) { setPreview(''); return; }
    const url = URL.createObjectURL(file); setPreview(url);
    return () => URL.revokeObjectURL(url);
  }, [file]);
  function chooseFile(next?: File) {
    if (!next || busy) return;
    setResults(null); setError('');
    setFile(null);
    if (!['image/jpeg', 'image/png', 'image/webp'].includes(next.type)) {
      setError(ar ? 'اختار صورة JPEG أو PNG أو WebP.' : 'Choose a JPEG, PNG, or WebP image.'); return;
    }
    if (next.size > 8 * 1024 * 1024) { setError(ar ? 'اختار صورة أصغر من 8 ميجابايت.' : 'Choose an image smaller than 8 MB.'); return; }
    setFile(next);
  }
  async function identify() {
    if (!file) return;
    controller.current = new AbortController();
    setBusy(true); setError(''); setResults(null);
    try {
      const result = await api<RecognitionResult>('/recognize', {
        method: 'POST', body: file, headers: { 'Content-Type': file.type },
        signal: AbortSignal.any([controller.current.signal, AbortSignal.timeout(60000)]),
      });
      setResults(result);
    } catch (e) { if (!controller.current.signal.aborted) setError(ar ? 'تعذر تحليل الصورة. حاول مجددًا.' : (e as Error).message); }
    finally { setBusy(false); }
  }
  return <div className="modal-backdrop" dir={ar ? 'rtl' : 'ltr'} lang={language}>
    <button className="modal-scrim" type="button" tabIndex={-1} onClick={onClose} aria-label={ar ? 'إغلاق التحليل' : 'Close identification'} />
    <section className="identify-modal" role="dialog" aria-modal="true" aria-labelledby="identify-title" onKeyDown={e => {
      if (e.key === 'Escape') onClose();
      if (e.key === 'Tab') {
        const nodes = [...e.currentTarget.querySelectorAll<HTMLElement>('button:not(:disabled), input:not([hidden]), a[href]')];
        const first = nodes[0], last = nodes[nodes.length - 1];
        if (e.shiftKey && document.activeElement === first) { e.preventDefault(); last?.focus(); }
        if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first?.focus(); }
      }
    }}>
      <button className="icon-button close" ref={close} onClick={onClose} aria-label={ar ? 'إغلاق التحليل' : 'Close identification'}><X /></button>
      <span className="eyebrow">{ar ? 'نظرة أقرب' : 'LOOK CLOSER'}</span><h2 id="identify-title">{ar ? 'ما هذه القطعة؟' : 'Which artifact is this?'}</h2>
      <p>{ar ? 'اختار صورة أو استخدم الكاميرا. تحليل الصورة يتم محليًا ولا تُحفظ.' : 'Choose a photo or use your camera. Images are analyzed locally and are not saved.'}</p>
      <input hidden ref={input} type="file" accept="image/jpeg,image/png,image/webp" capture="environment" onChange={e => chooseFile(e.target.files?.[0])} />
      <button onDragOver={e => e.preventDefault()} onDrop={e => { e.preventDefault(); chooseFile(e.dataTransfer.files[0]); }} className="upload-area" onClick={() => input.current?.click()} disabled={busy}>
        {preview ? <img src={preview} alt={ar ? 'الصورة المختارة' : 'Selected image'} /> : <><Camera size={36} /><strong>{ar ? 'اسحب الصورة هنا أو اختار صورة' : 'Drop an image here or choose a photo'}</strong><span>JPEG, PNG, WebP · 8 MB</span></>}
      </button>
      {file && <p className="file-name">{file.name}</p>}
      <button className="primary-button" onClick={identify} disabled={!file || busy}><Upload size={17} />{busy ? (ar ? 'بنفحص الصورة…' : 'Examining image…') : (ar ? 'حلّل القطعة' : 'Analyze artifact')}</button>
      {error && <p role="alert" className="error">{error}</p>}
      <div aria-live="polite">
        {results && <div className="recognition-analysis">
          <strong>{results.status === 'model_candidates' ? (ar ? 'فئات رشّحها النموذج' : 'Model candidate classes')
            : results.status === 'visual_references' ? (ar ? 'صور مرجعية متشابهة؛ الهوية غير مؤكدة' : 'Visually similar references; identity unknown')
              : (ar ? 'الأدلة البصرية غير كافية' : 'Insufficient visual evidence')}</strong>
          <p>{results.explanation[language].text}</p>
          <p>{ar ? 'الدرجات ليست احتمالات مؤكدة للهوية. لا يمكن استنتاج المادة أو قراءة النقوش من اللون والحواف فقط.' : results.note}</p>
          <div className="processing-stages">{(['original', 'enhanced', 'processed'] as const).map(stage => <figure key={stage}>
            <img src={results.stages[stage]} alt={ar ? ({original:'الصورة الأصلية',enhanced:'الصورة المحسّنة',processed:'مناطق الكشف'}[stage]) : stage} /><figcaption>{ar ? ({original:'الأصلية',enhanced:'تحسين شرطي',processed:'مناطق الكشف'}[stage]) : ({original:'Original',enhanced:'Conditional enhancement',processed:'Detection regions'}[stage])}</figcaption>
          </figure>)}</div>
          <p>{ar ? 'الإضاءة' : 'Brightness'}: {results.analysis.brightness} · {ar ? 'التباين' : 'Contrast'}: {results.analysis.contrast} · {ar ? 'الحواف' : 'Edge density'}: {results.analysis.edge_density}</p>
          {results.analysis.operations.length > 0 && <p>{ar ? 'تحسين مطبّق للعرض فقط: تباين تكيفي' : 'Display enhancement: adaptive contrast'}</p>}
          {results.candidates.map((candidate, i) => <div className="result" key={candidate.artifact_id}>
            <strong>{i + 1}. {(artifacts.find(a => a.id === candidate.artifact_id) ? artifactName(artifacts.find(a => a.id === candidate.artifact_id)!, language) : candidate.name)}</strong>
            <span>{ar ? 'درجة الكاشف غير مُعايرة' : 'Uncalibrated detector score'}: {candidate.confidence.toFixed(3)}</span>
            <p>{ar ? 'اكتشف النموذج منطقة تشبه هذه الفئة؛ لا يثبت ذلك الهوية.' : candidate.evidence}</p>
            <button onClick={() => { onSelect(candidate.artifact_id, 'model_candidate'); onClose(); }}>{t(language).choose}</button>
          </div>)}
          {results.similar.length > 0 && <strong>{ar ? 'أقرب صور مرجعية' : 'Nearest dataset reference photos'}</strong>}
          {results.similar.map((item, i) => <div className="result" key={item.artifact_id}>
            <span>{i + 1}. {(artifacts.find(a => a.id === item.artifact_id) ? artifactName(artifacts.find(a => a.id === item.artifact_id)!, language) : item.artifact_id)} · {ar ? 'مسافة بصرية غير مُعايرة' : 'Uncalibrated visual distance'} {item.distance.toFixed(3)}</span>
            <p>{ar ? 'تشابه عام في اللون والبنية؛ لا يثبت الهوية.' : item.warning}</p>
            <button onClick={() => { onSelect(item.artifact_id, 'visual_reference'); onClose(); }}>{t(language).choose}</button>
          </div>)}
        </div>}
      </div>
    </section>
  </div>;
}
