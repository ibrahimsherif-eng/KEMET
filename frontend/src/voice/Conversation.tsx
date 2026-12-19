import { useEffect, useRef, useState } from 'react';
import { providerLabel } from '../providerLabel';
import type { GuideReply } from './useVoiceGuide';

export default function Conversation({ messages, pending, ar, canRetry, retry }: {
  canRetry: boolean; retry: () => void;
  messages: { question: string; reply: GuideReply }[]; pending: boolean; ar: boolean;
}) {
  const end = useRef<HTMLDivElement>(null);
  const latest = messages.at(-1)?.reply;
  const [ready, setReady] = useState<GuideReply>();
  useEffect(() => {
    if (!latest || !['http_502', 'http_503', 'http_504', 'retry_wait', 'network',
      'rate_limit', 'cooldown', 'timeout', 'incomplete'].includes(latest.fallback_reason ?? '')) return;
    const timer = setTimeout(() => setReady(latest), (latest.retry_after ?? 0) * 1000);
    return () => clearTimeout(timer);
  }, [latest]);
  useEffect(() => { end.current?.scrollIntoView({ block: 'nearest' }); }, [messages, pending]);
  return <div className="voice-dialogue" role="log" aria-live="polite"
    aria-label={ar ? 'سجل المحادثة' : 'Conversation history'}>
    {!messages.length && <p className="guide-words">{ar
      ? 'ابدأ بسؤال عن القطعة. ستظهر الإجابات ومصادرها هنا.'
      : 'Start with a question about this object. Answers and their sources appear here.'}</p>}
    {messages.map((item, index) => <article className="conversation-turn" key={index}>
      <p className="visitor-words">{item.question}</p>
      <span className="voice-reply-source">{providerLabel(item.reply, ar)}</span>
      <p className="guide-words">{item.reply.answer}</p>
      {item.reply === latest && ready === latest &&
        <button disabled={!canRetry} onClick={retry}>{ar ? 'إعادة المحاولة مع Gemini' : 'Retry Gemini'}</button>}
      {item.reply.citations.map(source => <a key={source.url} href={source.url}
        target="_blank" rel="noreferrer">{source.title} ↗</a>)}
    </article>)}
    {pending && <p className="guide-typing" role="status">{ar ? 'جارٍ إعداد الإجابة…' : 'Preparing your answer…'}</p>}
    <div ref={end} />
  </div>;
}
