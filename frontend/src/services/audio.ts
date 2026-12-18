/** Captura de microfone, deteção simples de fim de fala no cliente e fila de reprodução. */

export class AudioQueue {
  private ctx: AudioContext | null = null;
  private queue: ArrayBuffer[] = [];
  private current: AudioBufferSourceNode | null = null;
  private playing = false;
  onIdle: (() => void) | null = null;
  rate = 1;

  private context() {
    this.ctx ??= new AudioContext();
    return this.ctx;
  }

  /** Deve ser chamado num gesto do utilizador (Safari/iOS). */
  unlock() {
    void this.context().resume();
  }

  enqueueBase64(b64: string) {
    const bin = atob(b64);
    const bytes = new Uint8Array(bin.length);
    for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
    this.queue.push(bytes.buffer);
    if (!this.playing) void this.next();
  }

  private async next() {
    const buf = this.queue.shift();
    if (!buf) {
      this.playing = false;
      this.onIdle?.();
      return;
    }
    this.playing = true;
    const ctx = this.context();
    const audio = await ctx.decodeAudioData(buf);
    const src = ctx.createBufferSource();
    src.buffer = audio;
    src.playbackRate.value = this.rate;
    src.connect(ctx.destination);
    src.onended = () => {
      if (this.current === src) {
        this.current = null;
        void this.next();
      }
    };
    this.current = src;
    src.start();
  }

  /** Interrupção: pára imediatamente e esvazia a fila. */
  stop() {
    this.queue = [];
    const c = this.current;
    this.current = null;
    this.playing = false;
    try {
      c?.stop();
    } catch {
      /* já parado */
    }
  }

  get isPlaying() {
    return this.playing;
  }
}

export function pickMimeType(): string {
  const candidates = ["audio/webm;codecs=opus", "audio/webm", "audio/mp4", "audio/ogg;codecs=opus"];
  return candidates.find((m) => typeof MediaRecorder !== "undefined" && MediaRecorder.isTypeSupported(m)) ?? "";
}

/** Deteção de fim de fala por energia RMS (cliente). O Silero VAD no servidor faz a verificação final. */
export class EndOfSpeechDetector {
  private speaking = false;
  private silenceMs = 0;
  constructor(
    private thresholdDb = -45,
    private hangoverMs = 900,
  ) {}

  /** Devolve "start", "end" ou null. */
  push(rmsDb: number, frameMs: number): "start" | "end" | null {
    if (rmsDb > this.thresholdDb) {
      this.silenceMs = 0;
      if (!this.speaking) {
        this.speaking = true;
        return "start";
      }
      return null;
    }
    if (this.speaking) {
      this.silenceMs += frameMs;
      if (this.silenceMs >= this.hangoverMs) {
        this.speaking = false;
        this.silenceMs = 0;
        return "end";
      }
    }
    return null;
  }
}

export function rmsDb(samples: Float32Array): number {
  let sum = 0;
  for (let i = 0; i < samples.length; i++) sum += samples[i] * samples[i];
  return 10 * Math.log10(sum / Math.max(1, samples.length) + 1e-12);
}

export class MicRecorder {
  private stream: MediaStream | null = null;
  private recorder: MediaRecorder | null = null;
  private chunks: Blob[] = [];
  private analyser: AnalyserNode | null = null;
  private ctx: AudioContext | null = null;
  private raf = 0;
  onLevel: ((db: number) => void) | null = null;

  async open(deviceId?: string) {
    this.stream = await navigator.mediaDevices.getUserMedia({
      audio: { deviceId: deviceId ? { exact: deviceId } : undefined, echoCancellation: true, noiseSuppression: true },
    });
    this.ctx = new AudioContext();
    const src = this.ctx.createMediaStreamSource(this.stream);
    this.analyser = this.ctx.createAnalyser();
    this.analyser.fftSize = 1024;
    src.connect(this.analyser);
    const buf = new Float32Array(this.analyser.fftSize);
    const tick = () => {
      this.analyser?.getFloatTimeDomainData(buf);
      this.onLevel?.(rmsDb(buf));
      this.raf = requestAnimationFrame(tick);
    };
    tick();
  }

  start() {
    if (!this.stream) throw new Error("Microfone não aberto");
    this.chunks = [];
    const mimeType = pickMimeType();
    this.recorder = new MediaRecorder(this.stream, mimeType ? { mimeType } : undefined);
    this.recorder.ondataavailable = (e) => e.data.size && this.chunks.push(e.data);
    this.recorder.start(250);
  }

  stop(): Promise<Blob> {
    return new Promise((resolve) => {
      const r = this.recorder;
      if (!r || r.state === "inactive") return resolve(new Blob());
      r.onstop = () => resolve(new Blob(this.chunks, { type: r.mimeType }));
      r.stop();
    });
  }

  get recording() {
    return this.recorder?.state === "recording";
  }

  close() {
    cancelAnimationFrame(this.raf);
    this.stream?.getTracks().forEach((t) => t.stop());
    void this.ctx?.close();
    this.stream = null;
  }
}
