/** A turn-based microphone session. Never records while the guide is speaking. */
export class VoiceEngine {
  private stream: MediaStream | null = null;
  private context: AudioContext | null = null;
  private recorder: MediaRecorder | null = null;
  private source: AudioBufferSourceNode | null = null;
  private timer: ReturnType<typeof setInterval> | null = null;
  private cancelled = false;
  private finishCapture: ((value: Blob | null) => void) | null = null;
  private finishPlayback: (() => void) | null = null;
  constructor(private level: (value: number) => void) {}

  async openPlayback() {
    this.cancelled = false;
    this.context = new AudioContext();
    try { await this.context.resume(); }
    catch (error) { this.close(); throw error; }
  }

  async open() {
    if (!navigator.mediaDevices?.getUserMedia || !window.MediaRecorder) {
      throw new Error('This browser cannot record audio. Use a recent Chrome or Edge on localhost or HTTPS.');
    }
    this.cancelled = false;
    this.context = new AudioContext();
    let stream: MediaStream;
    try {
      await this.context.resume();
      stream = await navigator.mediaDevices.getUserMedia({ audio: {
        echoCancellation: true, noiseSuppression: true, autoGainControl: true, channelCount: { ideal: 1 },
      } });
    } catch (error) { this.close(); throw error; }
    if (this.cancelled) { stream.getTracks().forEach(track => track.stop()); return; }
    this.stream = stream;
  }

  listen(): Promise<Blob | null> {
    if (!this.stream || !this.context || this.cancelled) return Promise.resolve(null);
    const mime = ['audio/webm;codecs=opus', 'audio/mp4', 'audio/ogg;codecs=opus']
      .find(value => MediaRecorder.isTypeSupported(value));
    if (!mime) return Promise.reject(new Error('No supported microphone recording format.'));
    const context = this.context;
    const input = context.createMediaStreamSource(this.stream);
    const analyser = context.createAnalyser(); analyser.fftSize = 2048;
    input.connect(analyser);
    const values = new Float32Array(analyser.fftSize);
    const recorder = new MediaRecorder(this.stream, { mimeType: mime, audioBitsPerSecond: 64000 });
    this.recorder = recorder;
    const chunks: Blob[] = [];
    const started = performance.now(); let lastVoice = started; let voiced = 0;
    const ambient: number[] = [];
    let threshold = 0.018;
    return new Promise((resolve, reject) => {
      this.finishCapture = resolve;
      const cleanup = () => {
        if (this.timer) clearInterval(this.timer); this.timer = null;
        input.disconnect(); analyser.disconnect(); this.level(0);
        this.recorder = null; this.finishCapture = null;
      };
      recorder.ondataavailable = event => { if (event.data.size) chunks.push(event.data); };
      recorder.onerror = () => { cleanup(); reject(new Error('Microphone recording failed.')); };
      recorder.onstop = () => {
        cleanup(); resolve(this.cancelled || voiced < 240 ? null : new Blob(chunks, { type: mime }));
      };
      recorder.start(250);
      this.timer = setInterval(() => {
        analyser.getFloatTimeDomainData(values);
        const rms = Math.sqrt(values.reduce((sum, value) => sum + value * value, 0) / values.length);
        this.level(Math.min(1, rms * 8));
        const now = performance.now();
        // Estimate the quiet floor before speech and freeze it during the utterance.
        if (voiced < 240) {
          ambient.push(rms);
          if (ambient.length > 25) ambient.shift();
          if (ambient.length >= 5) {
            const floor = [...ambient].sort((a, b) => a - b)[Math.floor(ambient.length / 5)];
            threshold = Math.max(0.006, Math.min(0.018, floor * 2.5));
          }
          if (now - lastVoice > 400) voiced = 0;
        }
        if (rms > threshold) { voiced += 80; lastVoice = now; }
        const finished = voiced >= 240 && now - lastVoice > 1600;
        const empty = voiced < 240 && now - started > 15000 && now - lastVoice > 400;
        if ((finished || empty || now - started > 25000) && recorder.state === 'recording') {
          if (this.timer) clearInterval(this.timer); this.timer = null; recorder.stop();
        }
      }, 80);
    });
  }

  async play(blob: Blob) {
    const context = this.context;
    if (!context || this.cancelled) return;
    const buffer = await context.decodeAudioData(await blob.arrayBuffer());
    if (this.cancelled) return;
    await context.resume();
    if (this.cancelled || this.context !== context) return;
    const source = context.createBufferSource(); source.buffer = buffer;
    const analyser = context.createAnalyser(); analyser.fftSize = 256;
    source.connect(analyser); analyser.connect(context.destination); this.source = source;
    const values = new Float32Array(analyser.fftSize);
    await new Promise<void>(resolve => {
      this.finishPlayback = resolve;
      source.onended = () => {
        if (this.timer) clearInterval(this.timer); this.timer = null;
        source.disconnect(); analyser.disconnect(); this.source = null;
        this.finishPlayback = null; this.level(0); resolve();
      };
      this.timer = setInterval(() => {
        analyser.getFloatTimeDomainData(values);
        const rms = Math.sqrt(values.reduce((sum, value) => sum + value * value, 0) / values.length);
        this.level(Math.min(1, rms * 6));
      }, 40);
      source.start();
    });
  }

  close() {
    this.cancelled = true;
    if (this.timer) clearInterval(this.timer); this.timer = null;
    if (this.recorder?.state === 'recording') this.recorder.stop();
    try { this.source?.stop(); } catch { /* Already finished. */ }
    this.finishCapture?.(null); this.finishPlayback?.();
    this.stream?.getTracks().forEach(track => track.stop()); this.stream = null;
    if (this.context && this.context.state !== 'closed') void this.context.close();
    this.context = null; this.level(0);
  }
}
