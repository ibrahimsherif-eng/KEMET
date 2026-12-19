import { Settings2 } from 'lucide-react';
import { t } from '../i18n';
import AiProviderKey from './AiProviderKey';

export default function VoiceSettings({ ar, active, statusLoaded, speechSource, onSpeechSource,
  neuralAvailable, profile, onProfile, profiles, playbackReady, deviceOnly, localOnly,
  onLocalOnly, onPreview, geminiReady, onKeyStatus, notice, shownError, quotaError }: {
  ar: boolean; active: boolean; statusLoaded: boolean; speechSource: string;
  onSpeechSource: (value: string) => void; neuralAvailable: boolean; profile: string;
  onProfile: (value: string) => void; profiles: string[]; playbackReady: boolean;
  deviceOnly: boolean; localOnly: boolean; onLocalOnly: (value: boolean) => void;
  onPreview: () => void; geminiReady: boolean; onKeyStatus: (configured: boolean) => void;
  notice: string; shownError: string;
  quotaError: boolean;
}) {
  const onlineVoice = speechSource === 'neural';
  const copy = t(ar ? 'ar' : 'en');
  return <details className="voice-options">
    <summary><Settings2 size={18} aria-hidden="true" />{ar ? 'إعدادات الصوت' : 'Voice settings'}</summary>
    <div className="voice-options-panel">
      <div className="voice-settings-section"><h2>{ar ? 'الصوت' : 'Speech'}</h2><div className="voice-tuning">
        <label htmlFor="speech-source">{ar ? 'طريقة الصوت' : 'Speech mode'}</label>
        <select id="speech-source" value={speechSource} disabled={active || !statusLoaded}
          onChange={e => onSpeechSource(e.target.value)}>
          {neuralAvailable && <option value="neural">{ar ? 'صوت طبيعي · عبر الإنترنت' : 'Neural voice · online'}</option>}
          <option value="local">{ar ? 'صوت محلي · بدون إنترنت' : 'Local voice · offline'}</option>
          <option value="device">{ar ? 'صوت مثبت على الجهاز' : 'Installed device voice'}</option>
        </select>
        <label htmlFor="guide-voice">{ar ? 'صوت المرشد' : 'Guide voice'}</label>
        <select id="guide-voice" value={profiles.includes(profile) ? profile : 'default'} disabled={active || deviceOnly}
          onChange={e => onProfile(e.target.value)}>
          <option value="default">{onlineVoice ? (ar ? 'الصوت الافتراضي' : 'Default narrator') : (ar ? 'ودود · الصوت الأصلي' : 'Warm · original voice')}</option>
          {profiles.includes('narrator') && <option value="narrator">{onlineVoice ? (ar ? 'شاكر · مصري' : 'Guy · English narrator') : (ar ? 'عمر · أسلوب وثائقي' : 'Omar · documentary narrator')}</option>}
          {profiles.includes('gentle') && <option value="gentle">{onlineVoice ? (ar ? 'سلمى · مصرية' : 'Jenny · English guide') : (ar ? 'نينا · هادئ' : 'Nina · calm guide')}</option>}
        </select>
        <button disabled={active || (!playbackReady && !deviceOnly)} onClick={onPreview}>
          {ar ? 'جرّب الصوت' : 'Preview voice'}</button>
      </div></div>
      <AiProviderKey language={ar ? 'ar' : 'en'} configured={geminiReady} onConfigured={onKeyStatus} />
      <div className="voice-settings-section voice-settings-privacy"><h2>{ar ? 'الخصوصية' : 'Privacy'}</h2>
      <label className="device-voice"><input type="checkbox" checked={localOnly} disabled={active}
        onChange={e => onLocalOnly(e.target.checked)} />{ar ? 'إجابات من السجلات المحلية فقط' : 'Local records only — no Gemini requests'}</label>
      <p className="voice-reset-note">{copy.voiceResetNote}</p>
      <p className="voice-privacy">{geminiReady && !localOnly
        ? (ar ? 'يُحوّل كلامك إلى نص محليًا ولا تُحفظ التسجيلات. يُرسل السؤال والمحادثة الأخيرة وسياق القطعة إلى Gemini. قد تخطئ الإجابات المولّدة.' : 'Microphone recordings are transcribed locally without saving them. Gemini receives the question, recent turns and catalog context. AI answers can contain errors.')
        : (ar ? 'الإجابات من الحقائق المسجلة محليًا. لا تُرسل الأسئلة إلى Gemini.' : 'Answers use locally registered facts. Questions are not sent to Gemini.')}</p>
      <p className="voice-privacy">{onlineVoice
        ? (ar ? 'الصوت الطبيعي يحتاج إنترنت: يُرسل نص الرد إلى خدمة Microsoft Edge الصوتية. التسجيلات تبقى محلية. عند تعذّر الخدمة، يُستخدم الصوت المحلي مع إشعار.' : 'Neural speech needs internet: reply text goes to Microsoft Edge’s speech service. Recordings stay local. If the service fails, the guide uses the offline voice and shows a notice.')
        : (ar ? 'الصوت المختار يعمل محليًا على جهازك.' : 'The selected voice runs locally on your device.')}</p>
      {notice && <p role="status">{notice}</p>}
      {shownError && <p className="voice-error" role="alert">{shownError} {quotaError && <a href="https://aistudio.google.com/usage" target="_blank" rel="noreferrer">{ar ? 'راجع حصة Gemini' : 'Check Gemini limits'}</a>}</p>}
      </div>
    </div>
  </details>;
}
