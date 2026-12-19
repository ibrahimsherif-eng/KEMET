import { useState, type FormEvent } from 'react';
import { api } from '../api';
import { t, type Language } from '../i18n';

type Status = { configured: boolean };

export default function AiProviderKey({ language, configured, onConfigured }: {
  language: Language; configured: boolean; onConfigured: (value: boolean) => void;
}) {
  const [key, setKey] = useState('');
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState('');
  const copy = t(language).apiKey;

  async function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!key.trim()) return;
    setBusy(true); setMessage('');
    try {
      const result = await api<Status>('/settings/ai-key', {
        method: 'PUT', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ key: key.trim() }),
      });
      onConfigured(result.configured);
      setKey('');
      setMessage(copy.saved);
    } catch (error) { setMessage(error instanceof Error ? error.message : String(error)); }
    finally { setBusy(false); }
  }

  async function remove() {
    setBusy(true); setMessage('');
    try {
      const result = await api<Status>('/settings/ai-key', { method: 'DELETE' });
      onConfigured(result.configured);
      setKey('');
      setMessage(copy.removed);
    } catch (error) { setMessage(error instanceof Error ? error.message : String(error)); }
    finally { setBusy(false); }
  }

  return <section className="voice-settings-section voice-provider" aria-labelledby="voice-provider-title">
    <div className="voice-provider-head"><h2 id="voice-provider-title">{copy.title}</h2>
      <span className="voice-provider-status">{configured ? copy.configured : copy.unconfigured}</span></div>
    <p className="voice-provider-current">{copy.provider}</p>
    <form onSubmit={event => void save(event)}>
      <label htmlFor="ai-provider-key">{copy.add}</label>
      <div className="voice-provider-input"><input id="ai-provider-key" type="password" value={key}
        onChange={event => setKey(event.target.value)} autoComplete="off" spellCheck={false}
        maxLength={512} placeholder={copy.placeholder} />
        <button type="submit" disabled={busy || !key.trim()}>{copy.save}</button></div>
    </form>
    {configured && <button className="voice-provider-remove" disabled={busy} onClick={() => void remove()}>
      {copy.remove}</button>}
    <p className="voice-provider-storage">{copy.storage}</p>
    {message && <p className="voice-provider-message" role="status">{message}</p>}
  </section>;
}
