import { lazy, Suspense, useEffect, useState } from 'react';
import { Camera, Mic, Send, Square } from 'lucide-react';
import { api, type Artifact } from '../api';
import Identify from '../components/Identify';
import ThemeToggle from '../components/ThemeToggle';
import type { Theme } from '../preferences';
import { useVoiceGuide, type GuideReply } from './useVoiceGuide';
import './voice.css';
import Conversation from './Conversation';
import VoiceSettings from './VoiceSettings';
import { artifactName, t, type Language } from '../i18n';
const Hologram = lazy(() => import('../three/Hologram'));

export default function VoiceMuseum({ onCollection, onArtifact, language, onLanguage, theme, onTheme, selectedArtifact }: { onCollection: () => void; onArtifact: (id: string) => void; language: Language; onLanguage: (value: Language) => void; theme: Theme; onTheme: (value: Theme) => void; selectedArtifact: string | null }) {
  const [artifacts, setArtifacts] = useState<Artifact[]>([]);
  const [selected, setSelected] = useState(selectedArtifact || '');
  const [identify, setIdentify] = useState(false);
  const [voiceReady, setVoiceReady] = useState(false);
  const [playbackReady, setPlaybackReady] = useState(false);
  const [profiles, setProfiles] = useState<string[]>(['default']);
  const [profile, setProfile] = useState('narrator');
  const [geminiReady, setGeminiReady] = useState(false);
  const [statusLoaded, setStatusLoaded] = useState(false);
  const [error, setError] = useState('');
  const [text, setText] = useState('');
  const [reduced, setReduced] = useState(false);
  const [speechSource, setSpeechSource] = useState('local');
  const [neuralAvailable, setNeuralAvailable] = useState(false);
  const deviceOnly = speechSource === 'device';
  const onlineVoice = speechSource === 'neural';
  const [localOnly, setLocalOnly] = useState(false);
  const [imageEvidence, setImageEvidence] = useState<'model_candidate' | 'visual_reference' | null>(null);
  const ar = language === 'ar';
  const copy = t(language);
  function receive(reply: GuideReply) {
    if (reply.artifact_id !== selected) setImageEvidence(null);
    setSelected(reply.artifact_id);
    if (reply.command === 'identify') setIdentify(true);
  }
  const voice = useVoiceGuide(selected, language, receive, deviceOnly, imageEvidence, localOnly,
    profiles.includes(profile) ? profile : 'default', onlineVoice);
  useEffect(() => {
    const controller = new AbortController();
    api<Artifact[]>('/artifacts', { signal: controller.signal })
      .then(list => { setArtifacts(list); setSelected(old => list.some(a => a.id === old) ? old : list[0]?.id || ''); })
      .catch(e => { if (!controller.signal.aborted) setError(e.message); });
    api<{ configured: boolean; voice_available: boolean; neural_available: boolean; speech: { profiles?: string[]; tts_configured: Record<string, boolean> } }>('/guide/status', { signal: controller.signal })
      .then(status => { setVoiceReady(status.voice_available); setGeminiReady(status.configured);
        setPlaybackReady(Object.values(status.speech.tts_configured).every(Boolean));
        setProfiles(status.speech.profiles || ['default']);
        setNeuralAvailable(status.neural_available);
        if (status.neural_available) setSpeechSource('neural');
        setStatusLoaded(true); })
      .catch(() => { if (!controller.signal.aborted) setStatusLoaded(true); });
    const motion = matchMedia('(prefers-reduced-motion: reduce)');
    const update = () => setReduced(motion.matches); update(); motion.addEventListener('change', update);
    return () => { controller.abort(); motion.removeEventListener('change', update); };
  }, []);
  useEffect(() => { if (selectedArtifact) setSelected(selectedArtifact); }, [selectedArtifact]);
  useEffect(() => {
    if (!selected || !window.location.hash.startsWith('#guide')) return;
    const url = new URL(window.location.href);
    url.hash = `guide/${encodeURIComponent(selected)}`;
    window.history.replaceState(null, '', url);
  }, [selected]);
  const artifact = artifacts.find(a => a.id === selected);
  const name = artifact ? artifactName(artifact, language) : '';
  const canAskGemini = geminiReady && !localOnly;
  const shownError = error || voice.error;
  const quotaError = /\b429\b|quota|rate.?limit|resource.?exhausted/i.test(shownError);
  const phases = {
    idle: ar ? 'جاهز أسمعك' : 'Ready when you are',
    permission: ar ? 'اسمح باستخدام الميكروفون' : 'Allow microphone access',
    listening: voice.retrySpeech
      ? (ar ? 'مسمعتش بوضوح، ممكن تعيد السؤال؟' : 'I didn’t catch that. Please say it again.')
      : (ar ? 'سامعك… اتفضل' : 'Listening… go ahead'),
    transcribing: ar ? 'بفهم كلامك…' : 'Transcribing your words…',
    thinking: ar ? 'براجع المعلومات…' : 'Checking the records…',
    preparing: ar ? 'بجهز الرد الصوتي…' : 'Preparing the voice…',
    speaking: ar ? 'كيمت بيتكلم' : 'Kemet is speaking',
    error: ar ? 'تعذّر تشغيل المرشد — تحقّق من الاتصال وحاول مجددًا' : 'Voice guide unavailable — check the connection and try again',
  };
  const voiceStatus = error ? (ar ? 'تعذّر تحميل حالة المرشد' : 'Could not load guide status')
    : voice.active ? phases[voice.phase]
    : !statusLoaded ? (ar ? 'جارٍ فحص المرشد…' : 'Checking guide…')
      : !voiceReady ? (ar ? 'الصوت غير جاهز؛ يمكنك السؤال كتابةً' : 'Voice is unavailable; ask by text instead')
        : !artifact ? (ar ? 'لا توجد قطعة مختارة' : 'No artifact selected') : phases[voice.phase];
  function choose(id: string, evidence?: 'model_candidate' | 'visual_reference') {
    voice.reset(); setText(''); setSelected(id); setImageEvidence(evidence || null);
  }
  const avatar = <Suspense fallback={<p>{ar ? 'بجهز المرشد…' : 'Preparing your guide…'}</p>}>
    <Hologram level={voice.level} mood={voice.phase === 'speaking' ? 'speaking' : voice.phase === 'listening' ? 'listening' : ['thinking', 'preparing', 'transcribing'].includes(voice.phase) ? 'thinking' : 'idle'} artifactId={selected} reduced={reduced} ar={ar} />
  </Suspense>;
  return <div className="voice-app" dir={ar ? 'rtl' : 'ltr'} lang={language}>
    <a className="skip-link" href="#voice-main">{ar ? 'انتقل إلى المرشد' : 'Skip to guide'}</a>
    <header className="voice-header"><a className="voice-brand" href="/"><span>KEMET</span><small>{ar ? 'دليل التراث المصري' : 'Egyptian heritage guide'}</small></a>
      <div><button onClick={() => { voice.stop(); onCollection(); }}>{ar ? 'استكشف المجموعة' : 'Explore collection'}</button>
        {artifact && <button onClick={() => { voice.stop(); onArtifact(artifact.id); }}>{ar ? 'سجل القطعة' : 'Artifact record'}</button>}
        <button onClick={() => { voice.reset(); onLanguage(ar ? 'en' : 'ar'); }}>{ar ? 'English' : 'العربية'}</button>
        <ThemeToggle theme={theme} language={language} onChange={onTheme} /></div>
    </header>
    <main className="voice-main" id="voice-main">
      <div className="voice-heading"><span className="voice-eyebrow">{ar ? 'دليل القطع الأثرية' : 'Artifact guide'}</span>
        <h1>{ar ? 'اسأل كيمت عن القطعة' : 'Ask Kemet about an artifact'}</h1>
        <p>{ar ? 'اختر قطعة من المجموعة، ثم اسأل كتابةً أو صوتًا' : 'Choose an object, then ask by text or voice'}</p></div>
      <VoiceSettings ar={ar} active={voice.active} statusLoaded={statusLoaded} speechSource={speechSource}
        onSpeechSource={setSpeechSource} neuralAvailable={neuralAvailable} profile={profile} onProfile={setProfile}
        profiles={profiles} playbackReady={playbackReady} deviceOnly={deviceOnly} localOnly={localOnly}
        onLocalOnly={value => { voice.reset(); setLocalOnly(value); }}
        onPreview={() => void voice.readAloud(ar
          ? 'أهلًا بك. أنا كيمت، مرشدك في هذه الجولة. اختر قطعة، ولنكتشف قصتها معًا.'
          : "Welcome. I'm Kemet, your guide for this visit. Choose an object, and let's explore its story together.")}
        geminiReady={geminiReady} onKeyStatus={setGeminiReady} notice={voice.notice} shownError={shownError} quotaError={quotaError} />
      <div className="voice-action"><div role="status" className="voice-status">{voiceStatus}</div>
        <button className={`voice-start phase-${voice.phase}`} disabled={!voice.active && (!voiceReady || !artifact)} onClick={() => voice.active ? voice.stop() : void voice.start()}>
          {voice.active ? <Square size={20} /> : <Mic size={22} />}{voice.active ? (ar ? 'إيقاف المحادثة' : 'Stop conversation') : (ar ? 'ابدأ الكلام مع كيمت' : 'Talk to Kemet')}</button>
        <p>{ar ? 'اضغط مرة واحدة واسمح باستخدام الميكروفون.' : 'Start once and allow microphone access.'}</p>
        <div className="voice-mode-status" aria-label={copy.guideModes}>
          <span>{canAskGemini ? copy.geminiFacts : copy.localRecords}</span>
          <span>{speechSource === 'neural' ? copy.neuralVoice : deviceOnly ? copy.deviceVoice : copy.offlineVoice}</span>
        </div>
      </div>
      {shownError && <p className="voice-error-inline" role="alert">{shownError} {quotaError && <a href="https://aistudio.google.com/usage" target="_blank" rel="noreferrer">{ar ? 'راجع حصة Gemini' : 'Check Gemini limits'}</a>}</p>}
      <div className="voice-stage">
        <aside className="voice-record"><span className="voice-eyebrow">{ar ? 'القطعة المختارة' : 'Selected object'}{artifact?.museum_id && <bdi> · {artifact.museum_id}</bdi>}</span>
          {artifact?.preview_url && <img key={artifact.id} src={artifact.preview_url} alt={name} />}
          <h2>{name}</h2><p className="voice-record-status">{imageEvidence ? (ar ? 'اختيار من صورة؛ الهوية غير مؤكدة' : 'Selected from a photo; identity unconfirmed') : artifact?.facts.length ? (ar ? 'سجل بمصادر موثقة' : 'Source-backed record') : artifact?.has_subject
            ? (ar ? 'خلفية موثقة عن الاسم · هوية القطعة قيد التحقق' : 'Sourced background · Object unverified')
            : (ar ? 'اسم الفهرس فقط' : 'Catalog label only')}</p>
          {artifact?.period && <div className="voice-record-fact"><span>{copy.periodLabel}</span><strong>{ar ? artifact.period_ar || artifact.period : artifact.period}</strong></div>}
          <label>{ar ? 'اختار قطعة' : 'Choose an artifact'}<select value={selected} onChange={e => choose(e.target.value)}>
            {artifacts.map(a => <option key={a.id} value={a.id}>{artifactName(a, language)}</option>)}</select></label>
          <button onClick={() => { voice.stop(); setIdentify(true); }}><Camera size={17} />{ar ? 'تعرّف على صورة' : 'Identify a photo'}</button>
        </aside>
        <section className={`holo-stage phase-${voice.phase}`} aria-label={ar ? 'المرشد الافتراضي المتحرك' : 'Animated virtual guide'}>
          {avatar}
          
        </section>
        <aside className={`voice-conversation ${voice.messages.length ? '' : 'empty'}`}><div className="conversation-heading"><h2>{ar ? 'المرشد' : 'Your guide'}</h2>
          {voice.messages.length > 0 && <button disabled={voice.active} onClick={voice.reset}>{ar ? 'محادثة جديدة' : 'New conversation'}</button>}</div>
          <Conversation messages={voice.messages} pending={voice.phase === 'thinking'} ar={ar}
            canRetry={voice.canRetry} retry={voice.retryLast} />
          {voice.reply && <button disabled={voice.active || (!playbackReady && !deviceOnly)}
            onClick={() => void voice.readAloud(voice.reply!.answer)}>{ar ? 'استمع إلى الرد' : 'Listen to answer'}</button>}
          {!voice.messages.length && <div className="guide-suggestions">{(ar
            ? (artifact?.facts.length ? ['ما المعلومات المتاحة؟', 'مم صنعت؟', 'متى صنعت؟'] : canAskGemini ? ['من هذا؟', 'ما أهمية هذه القطعة؟', 'اشرح سياقها التاريخي'] : ['من هذا؟'])
            : (artifact?.facts.length ? ['Tell me about this artifact', 'What is it made of?', 'When was it made?'] : canAskGemini ? ['Who is this?', 'Why is this significant?', 'Explain its historical context'] : ['Who is this?'])).map(question =>
            <button key={question} disabled={voice.active || !artifact} onClick={() => setText(question)}>{question}</button>)}</div>}
          <form className="voice-question" onSubmit={async e => { e.preventDefault(); if (await voice.typedQuestion(text)) setText(''); }}>
            <label htmlFor="voice-question-input">{ar ? 'اكتب سؤالك' : 'Ask by text'}</label>
            <div><input id="voice-question-input" disabled={voice.active} maxLength={1000} value={text} onChange={e => setText(e.target.value)} placeholder={ar ? 'ما المعلومات المتاحة؟' : 'What do we know about this object?'} />
              <button aria-label={ar ? 'اسأل' : 'Ask'} disabled={voice.active || !artifact || !text.trim()}><Send size={18} aria-hidden="true" /></button></div>
          </form>
        </aside>
      </div>
    </main>
    {identify && <Identify artifacts={artifacts} language={language} onSelect={choose} onClose={() => setIdentify(false)} />}
  </div>;
}
