/** Browser/OS voices use no provider TTS requests. Availability depends on the device. */
export class DeviceVoiceUnavailableError extends Error {}

export class DeviceSpeech {
  private finish: (() => void) | null = null;
  private utterance: SpeechSynthesisUtterance | null = null;
  speak(text: string, language: 'ar' | 'en'): Promise<void> {
    if (!('speechSynthesis' in window)) return Promise.reject(new DeviceVoiceUnavailableError(
      'No installed browser voice is available. Using the local guide voice instead.'));
    this.cancel();
    const synth = window.speechSynthesis;
    const utterance = new SpeechSynthesisUtterance(text);
    this.utterance = utterance;
    utterance.lang = language === 'ar' ? 'ar-EG' : 'en-US';
    const voices = synth.getVoices().filter(v => v.localService && v.lang.toLowerCase().startsWith(language));
    if (!voices.length) return Promise.reject(new DeviceVoiceUnavailableError(
      `No installed ${language === 'ar' ? 'Arabic' : 'English'} device voice is available. ` +
      'Using the configured local guide voice instead.'));
    // Gender isn't standardized in Web Speech; prefer known male voice names if present.
    utterance.voice = voices.find(v => /hamed|naayf|hazem|guy|david|mark|male\b/i.test(v.name))
      ?? voices[0] ?? null;
    utterance.rate = 0.95;
    return new Promise((resolve, reject) => {
      const timer = setTimeout(() => { synth.cancel(); cleanup(); reject(new Error(
        'تعذّر تشغيل صوت الجهاز. تأكد من وجود صوت للغة المطلوبة في إعدادات النظام.')); }, 90000);
      const cleanup = () => { clearTimeout(timer); this.finish = null; this.utterance = null; };
      this.finish = () => { cleanup(); resolve(); };
      utterance.onend = () => { cleanup(); resolve(); };
      utterance.onerror = () => { cleanup(); reject(new Error(
        'تعذّر تشغيل صوت الجهاز. جرّب Chrome أو Edge وتأكد من تثبيت صوت عربي.')); };
      synth.speak(utterance);
    });
  }
  cancel() {
    if (this.utterance) { this.utterance.onend = null; this.utterance.onerror = null; }
    this.finish?.();
    if ('speechSynthesis' in window) window.speechSynthesis.cancel();
  }
}
