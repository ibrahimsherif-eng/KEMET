import { useEffect, useRef, useState } from 'react';
import { api, type ProviderInfo, type Source } from '../api';
import { VoiceEngine } from './engine';
import { playLocal } from './localPlayback';
import { DeviceSpeech, DeviceVoiceUnavailableError } from './deviceSpeech';

export type GuideReply = ProviderInfo & { answer: string; artifact_id: string; command: string;
  citations: Source[]; grounded: boolean };
export type Phase = 'idle' | 'permission' | 'listening' | 'transcribing' | 'thinking' | 'preparing' | 'speaking' | 'error';
type Turn = { role: 'user' | 'assistant'; text: string };

export function useVoiceGuide(artifact: string, language: 'ar' | 'en', onReply: (reply: GuideReply) => void,
  deviceOnly = false, imageEvidence: 'model_candidate' | 'visual_reference' | null = null,
  localOnly = false, profile = 'default', onlineVoice = false) {
  const [phase, setPhase] = useState<Phase>('idle');
  const [level, setLevel] = useState(0);
  const [transcript, setTranscript] = useState('');
  const [reply, setReply] = useState<GuideReply | null>(null);
  const [messages, setMessages] = useState<{ question: string; reply: GuideReply }[]>([]);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');
  const [retrySpeech, setRetrySpeech] = useState(false);
  const deviceSpeech = useRef(new DeviceSpeech());
  const useDevice = useRef(deviceOnly);
  const useOnline = useRef(onlineVoice);
  const options = useRef({ artifact, language, onReply, imageEvidence, localOnly, profile, onlineVoice });
  options.current = { artifact, language, onReply, imageEvidence, localOnly, profile, onlineVoice };
  const engine = useRef<VoiceEngine | null>(null);
  const abort = useRef<AbortController | null>(null);
  const session = useRef(0);
  const active = useRef(false);
  const history = useRef<Turn[]>([]);
  const lastAnswer = useRef('');
  const previous = useRef<{ history: Turn[]; spoken: boolean; question: string } | null>(null);

  function stop() {
    active.current = false; session.current++;
    abort.current?.abort(); engine.current?.close(); engine.current = null;
    deviceSpeech.current.cancel();
    setRetrySpeech(false); setPhase('idle');
  }
  useEffect(() => () => { active.current = false; session.current++;
    abort.current?.abort(); engine.current?.close(); deviceSpeech.current.cancel(); }, []);

  async function speak(text: string, id: number) {
    if (id !== session.current || !active.current) return;
    if (useDevice.current) {
      setPhase('speaking');
      try {
        await deviceSpeech.current.speak(text, options.current.language); return;
      } catch (error) {
        if (id !== session.current || !active.current) return;
        if (!(error instanceof DeviceVoiceUnavailableError)) throw error;
        useDevice.current = false;
        setNotice(error.message);
      }
    }
    setPhase('preparing');
    const requestSpeech = (text: string, online: boolean) => fetch('/api/speech/synthesize', { method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ text, language: options.current.language, profile: options.current.profile,
        engine: online ? 'neural' : 'local' }),
      signal: AbortSignal.any([abort.current!.signal, AbortSignal.timeout(120000)]),
    });
    const current = () => id === session.current && active.current;
    const readAudio = async (response: Response) => {
      if (!response.ok) {
        const body = await response.json().catch(() => ({}));
        throw new Error(body.detail || 'Voice generation failed.');
      }
      return response.blob();
    };
    const play = async (audio: Blob) => {
      if (!current()) return;
      setPhase('speaking'); await engine.current?.play(audio);
      if (current()) setPhase('preparing');
    };
    if (useOnline.current) {
      const response = await requestSpeech(text, true);
      if (!current()) return;
      if (response.status !== 503) return play(await readAudio(response));
      useOnline.current = false;
      setNotice(options.current.language === 'ar'
        ? 'الصوت عبر الإنترنت غير متاح. أستخدم الصوت المحلي حتى نهاية المحادثة.'
        : 'The online voice is unavailable. Using the offline voice for this session.');
    }
    await playLocal(text, chunk => requestSpeech(chunk, false).then(readAudio), play, current);
  }

  async function submitTurn(text: string, id: number, spoken = false, retry = false) {
    setTranscript(text); setPhase('thinking');
    const current = options.current;
    const context = retry && previous.current ? previous.current.history : history.current.slice(-8);
    const result = await api<GuideReply>('/guide', { method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ artifact_id: current.artifact, question: text,
        language: current.language, history: context,
        image_evidence: current.imageEvidence, local_only: current.localOnly }),
      signal: abort.current!.signal });
    if (id !== session.current) return;
    const changed = result.artifact_id !== current.artifact;
    previous.current = { history: context, spoken, question: text };
    history.current = context;
    if (changed) {
      history.current = [];
      lastAnswer.current = '';
      options.current = { ...current, artifact: result.artifact_id, imageEvidence: null };
    }
    if (result.command === 'repeat' && lastAnswer.current) result.answer = lastAnswer.current;
    setReply(result);
    const turn = { question: text, reply: result };
    setMessages(old => changed ? [turn] : [...(retry ? old.slice(0, -1) : old), turn].slice(-12));
    if (result.command === 'answer' && (!result.fallback_reason || result.grounded)) {
      history.current = [...history.current, { role: 'user', text },
        { role: 'assistant', text: result.answer }].slice(-8) as Turn[];
    }
    lastAnswer.current = result.answer;
    current.onReply(result);
    return result;
  }

  async function question(text: string, id: number, retry = false) {
    const result = await submitTurn(text, id, true, retry);
    if (!result || !active.current) return;
    await speak(result.answer, id);
    if (id === session.current && ['pause', 'identify'].includes(result.command)) stop();
  }

  async function start(retryText?: string) {
    if (active.current || (!retryText && !['idle', 'error'].includes(phase))) return;
    const id = ++session.current; active.current = true; setError(''); setRetrySpeech(false); setPhase('permission');
    useDevice.current = deviceOnly; useOnline.current = onlineVoice; setNotice('');
    abort.current = new AbortController();
    const microphone = new VoiceEngine(setLevel); engine.current = microphone;
    try {
      await microphone.open();
      if (id !== session.current) return;
      if (retryText) await question(retryText, id, true);
      let quiet = 0;
      while (active.current && id === session.current) {
        setPhase('listening');
        const audio = await microphone.listen();
        if (!active.current || id !== session.current) break;
        if (!audio) { if (++quiet >= 3) { stop(); break; } continue; }
        setPhase('transcribing');
        const result = await api<{ transcript: string }>(`/speech/transcribe?language=${options.current.language}`, {
          method: 'POST', body: audio, headers: { 'Content-Type': audio.type },
          signal: abort.current!.signal });
        if (!active.current || id !== session.current) break;
        if (result.transcript.trim()) {
          setRetrySpeech(false); quiet = 0; await question(result.transcript, id);
        } else {
          setRetrySpeech(true);
          if (++quiet >= 3) { stop(); break; }
        }
      }
    } catch (e) {
      if (id !== session.current) return;
      active.current = false; microphone.close(); abort.current?.abort();
      setError((e as Error).message); setPhase('error');
    }
  }

  async function typedQuestion(text: string, retry = false) {
    if (active.current || !['idle', 'error'].includes(phase) || !text.trim()) return;
    const id = ++session.current; active.current = true; abort.current = new AbortController();
    setError(''); setTranscript(text); setPhase('thinking');
    try {
      if (!await submitTurn(text, id, false, retry)) return;
      setPhase('idle');
      return true;
    } catch (e) { if (id === session.current) { setError((e as Error).message); setPhase('error'); } }
    finally { if (id === session.current) active.current = false; }
    return false;
  }
  async function readAloud(text: string) {
    if (active.current || !['idle', 'error'].includes(phase) || !text.trim()) return;
    const id = ++session.current; active.current = true;
    abort.current = new AbortController(); useDevice.current = deviceOnly; useOnline.current = onlineVoice;
    setError(''); setNotice(''); setPhase('preparing');
    const player = new VoiceEngine(setLevel); engine.current = player;
    try {
      await player.openPlayback();
      await speak(text, id);
      if (id === session.current) stop();
    } catch (e) {
      if (id !== session.current) return;
      active.current = false; player.close(); abort.current?.abort();
      setError((e as Error).message); setPhase('error');
    }
  }
  function retryLast() {
    const turn = previous.current;
    if (!turn || !['idle', 'error', 'listening'].includes(phase)) return;
    if (phase === 'listening') {
      if (!turn.spoken) return;
      stop();
      void start(turn.question);
    } else void typedQuestion(turn.question, true);
  }
  function reset() { stop(); previous.current = null; history.current = []; lastAnswer.current = ''; setMessages([]); setReply(null); setTranscript(''); setError(''); }
  const canRetry = ['idle', 'error'].includes(phase) || (phase === 'listening' && !!previous.current?.spoken);
  return { phase, level, transcript, retrySpeech, retryLast, canRetry, reply, messages, error, notice, start, stop, reset, typedQuestion, readAloud,
    active: !['idle', 'error'].includes(phase) };
}
