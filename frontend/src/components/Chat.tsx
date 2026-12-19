import { useEffect, useRef, useState } from 'react';
import { BookOpen, Send } from 'lucide-react';
import { api, type Artifact, type Reply } from '../api';
import { providerLabel } from '../providerLabel';
import type { MuseumAction } from '../three/actions_gen';

type Message = { role: 'user' | 'assistant'; text: string; reply?: Reply };
export default function Chat({ artifact, language, onActions, imageEvidence }: {
  artifact: Artifact; language: 'en' | 'ar'; onActions: (actions: MuseumAction[]) => void;
  imageEvidence: 'model_candidate' | 'visual_reference' | null;
}) {
  const [messages, setMessages] = useState<Message[]>([]);
  const [question, setQuestion] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const abort = useRef<AbortController | null>(null);
  const end = useRef<HTMLDivElement>(null);
  useEffect(() => () => abort.current?.abort(), []);
  useEffect(() => {
    if (messages.length) {
      const panel = end.current?.parentElement;
      panel?.scrollTo({ top: panel.scrollHeight, behavior: 'smooth' });
    }
  }, [messages]);
  async function send(text: string) {
    if (!text.trim() || busy) return;
    abort.current = new AbortController();
    setQuestion(''); setError(''); setBusy(true);
    setMessages(old => [...old, { role: 'user', text }]);
    try {
      const reply = await api<Reply>('/chat', {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ artifact_id: artifact.id, question: text, language,
          image_evidence: imageEvidence,
          history: messages.slice(-8).map(m => ({ role: m.role, text: m.text })) }),
        signal: AbortSignal.any([abort.current.signal, AbortSignal.timeout(60000)]),
      });
      if (!abort.current.signal.aborted) {
        setMessages(old => [...old, { role: 'assistant', text: reply.answer, reply }]);
        onActions(reply.actions);
      }
    } catch (e) { if (!abort.current.signal.aborted) setError((e as Error).message); }
    finally { setBusy(false); }
  }
  const suggestions = !artifact.facts.length ? (language === 'ar' ? ['من هذا؟', 'ما أهمية هذه القطعة؟'] : ['Who is this?', 'Why is this significant?'])
    : language === 'ar' ? ['نبذة عن القطعة', 'ما هي المواد؟', 'من أي عصر؟'] : ['Tell me about it', 'What is it made of?', 'Which period is it from?'];
  return <section className="chat-panel" aria-label="Artifact guide">
    <div className="panel-heading"><div className="guide-icon"><BookOpen size={19} /></div><div><h2>{language === 'ar' ? 'المرشد' : 'Artifact guide'}</h2><span>{language === 'ar' ? 'اسأل عن القطعة وتاريخها' : 'Ask about the object and its history'}</span></div><span className="language-tag">{language.toUpperCase()}</span></div>
    <div className="messages" aria-live="polite">
      <div className="welcome"><span className="eyebrow">{language === 'ar' ? 'سجل القطعة' : 'Artifact record'}</span>
        <h3>{language === 'ar' ? 'ما الذي نعرفه؟' : 'What would you like to know?'}</h3>
        <p>{language === 'ar' ? `اسأل عن ${artifact.name_ar || artifact.name} ومصادر المعلومات المتاحة.`
          : `Ask about ${artifact.name} and the sources available for its record.`}</p></div>
      <div className="message assistant"><BookOpen size={18} /><p>{artifact.facts.length
        ? (language === 'ar' ? 'يتوفر سجل موثق لهذه القطعة.' : 'This artifact has a museum record available for context.')
        : (language === 'ar' ? 'اسم الفهرس لا يؤكد الهوية؛ سأميّز بينه وبين المعلومات التاريخية الموثقة.' : 'The catalog label does not confirm identity. I’ll distinguish it from sourced history.')}</p></div>
      {messages.map((message, i) => <div key={i} className={`message ${message.role}`}>
        <p dir="auto">{message.text}</p>
        {message.reply && <small>{providerLabel(message.reply, language === 'ar')}</small>}
        {message.reply?.citations.map(source => <a className="citation" key={source.url} href={source.url} target="_blank" rel="noreferrer"><BookOpen size={13} />{source.publisher}</a>)}
      </div>)}
      {busy && <p className="thinking">{language === 'ar' ? 'أراجع سجل القطعة…' : 'Checking the artifact record…'}</p>}
      <div ref={end} />
    </div>
    <div className="chat-bottom"><div className="suggestions">{suggestions.map(text => <button disabled={busy} key={text} onClick={() => send(text)}>{text}</button>)}</div>
      {error && <p role="alert" className="error">{error}</p>}
      <form onSubmit={e => { e.preventDefault(); send(question); }}><input dir="auto" maxLength={1000} value={question} onChange={e => setQuestion(e.target.value)} placeholder={language === 'ar' ? 'اسأل عن هذه القطعة…' : 'Ask about this artifact…'} aria-label="Your question" /><button aria-label="Send question" disabled={busy || !question.trim()}><Send size={18} /></button></form>
      <small>{language === 'ar' ? 'تمييز واضح بين الفهرس والمعلومات الموثقة' : 'Catalog labels and sourced facts stay distinct'}</small>
    </div>
  </section>;
}
