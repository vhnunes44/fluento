import { useCallback, useEffect, useRef, useState } from "react";
import type { MessageKey } from "../../i18n";
import { api, type Metrics, type Session, type Teacher, type TurnEvent } from "../../services/api";
import { AudioQueue, EndOfSpeechDetector, MicRecorder } from "../../services/audio";

type Line = { id: string; role: "user" | "assistant" | "system"; text: string; note?: string };
type Phase = "idle" | "listening" | "recording" | "transcribing" | "thinking" | "speaking";

type Props = {
  session: Session;
  teacher: Teacher | null;
  voiceId: string | null;
  t: (k: MessageKey) => string;
  onEnd: () => void;
};

const METRIC_LABELS: [string, string][] = [
  ["stt_ms", "STT"],
  ["llm_ttft_ms", "LLM 1.º token"],
  ["llm_tokens_per_s", "tokens/s"],
  ["tts_first_chunk_ms", "TTS 1.ª frase"],
  ["time_to_first_audio_ms", "até ao 1.º áudio"],
  ["total_ms", "total"],
];

export function ConversationView({ session, teacher, voiceId, t, onEnd }: Props) {
  const [lines, setLines] = useState<Line[]>([]);
  const [input, setInput] = useState("");
  const [phase, setPhase] = useState<Phase>("idle");
  const [metrics, setMetrics] = useState<Metrics | null>(null);
  const [showText, setShowText] = useState(true);
  const [auto, setAuto] = useState(false);
  const [speed, setSpeed] = useState(1);
  const [error, setError] = useState<string | null>(null);
  const [level, setLevel] = useState(-90);

  const abortRef = useRef<AbortController | null>(null);
  const queue = useRef(new AudioQueue());
  const mic = useRef<MicRecorder | null>(null);
  const lastAudio = useRef<string[]>([]);
  const autoRef = useRef(auto);
  const phaseRef = useRef(phase);
  const listRef = useRef<HTMLDivElement>(null);
  autoRef.current = auto;
  phaseRef.current = phase;

  useEffect(() => {
    listRef.current?.scrollTo({ top: listRef.current.scrollHeight, behavior: "smooth" });
  }, [lines]);

  useEffect(() => () => {
    abortRef.current?.abort();
    queue.current.stop();
    mic.current?.close();
  }, []);

  const startListening = useCallback(() => {
    if (!autoRef.current || !mic.current) return;
    mic.current.start();
    setPhase("listening");
  }, []);

  useEffect(() => {
    queue.current.onIdle = () => {
      if (phaseRef.current === "speaking") {
        setPhase("idle");
        startListening();
      }
    };
  }, [startListening]);

  const runTurn = useCallback(
    async (events: AsyncGenerator<TurnEvent>, userText?: string) => {
      const asstId = crypto.randomUUID();
      if (userText) setLines((l) => [...l, { id: crypto.randomUUID(), role: "user", text: userText }]);
      setLines((l) => [...l, { id: asstId, role: "assistant", text: "" }]);
      lastAudio.current = [];
      let gotAudio = false;
      try {
        for await (const ev of events) {
          switch (ev.type) {
            case "state":
              if (ev.state === "TRANSCRIBING") setPhase("transcribing");
              else if (ev.state === "THINKING") setPhase("thinking");
              else if (ev.state === "ASSISTANT_SPEAKING") setPhase("speaking");
              break;
            case "transcript":
              setLines((l) => {
                const i = l.findIndex((x) => x.id === asstId);
                const copy = [...l];
                copy.splice(i, 0, { id: crypto.randomUUID(), role: "user", text: ev.text, note: ev.language ?? undefined });
                return copy;
              });
              break;
            case "token":
              setLines((l) => l.map((x) => (x.id === asstId ? { ...x, text: x.text + ev.text } : x)));
              break;
            case "audio":
              gotAudio = true;
              lastAudio.current.push(ev.wav_b64);
              queue.current.enqueueBase64(ev.wav_b64);
              break;
            case "metrics":
              setMetrics(ev.metrics);
              break;
            case "no_speech":
              setLines((l) => l.filter((x) => x.id !== asstId));
              setError(ev.message);
              break;
            case "error":
              setLines((l) => l.filter((x) => x.id !== asstId || x.text));
              setError(ev.message);
              break;
          }
        }
      } catch (e) {
        if ((e as Error).name !== "AbortError") setError((e as Error).message);
      } finally {
        abortRef.current = null;
        if (!gotAudio || !queue.current.isPlaying) {
          setPhase("idle");
          startListening();
        }
      }
    },
    [startListening],
  );

  const sendText = async () => {
    const text = input.trim();
    if (!text || abortRef.current) return;
    setInput("");
    setError(null);
    queue.current.unlock();
    abortRef.current = new AbortController();
    setPhase("thinking");
    await runTurn(api.sendText(session.id, text, abortRef.current.signal), text);
  };

  const ensureMic = async () => {
    if (mic.current) return mic.current;
    const m = new MicRecorder();
    m.onLevel = (db) => setLevel(db);
    try {
      await m.open();
    } catch {
      setError(t("micDenied"));
      throw new Error("mic");
    }
    mic.current = m;
    return m;
  };

  const sendRecording = async () => {
    const m = mic.current;
    if (!m?.recording) return;
    const blob = await m.stop();
    if (blob.size < 2000) {
      setPhase("idle");
      startListening();
      return;
    }
    abortRef.current = new AbortController();
    setPhase("transcribing");
    await runTurn(api.sendVoice(session.id, blob, voiceId, speed, abortRef.current.signal));
  };

  // Push-to-talk
  const pttDown = async () => {
    setError(null);
    queue.current.unlock();
    interrupt();
    const m = await ensureMic().catch(() => null);
    if (!m) return;
    m.start();
    setPhase("recording");
  };
  const pttUp = () => void sendRecording();

  // Modo automático: deteção de fim de fala no cliente (energia) + Silero no servidor.
  const detector = useRef(new EndOfSpeechDetector());
  const heard = useRef(false);
  useEffect(() => {
    if (!auto || phase !== "listening") return;
    const ev = detector.current.push(level, 16);
    if (ev === "start") heard.current = true;
    if (ev === "end" && heard.current) {
      heard.current = false;
      void sendRecording();
    }
  }, [level, auto, phase]); // eslint-disable-line react-hooks/exhaustive-deps

  const toggleAuto = async () => {
    queue.current.unlock();
    if (auto) {
      setAuto(false);
      if (mic.current?.recording) await mic.current.stop();
      setPhase("idle");
      return;
    }
    const m = await ensureMic().catch(() => null);
    if (!m) return;
    setAuto(true);
    autoRef.current = true;
    if (!abortRef.current && !queue.current.isPlaying) startListening();
  };

  const interrupt = () => {
    abortRef.current?.abort();
    abortRef.current = null;
    queue.current.stop();
    if (phaseRef.current !== "recording") setPhase("idle");
  };

  const repeat = () => {
    queue.current.unlock();
    queue.current.stop();
    lastAudio.current.forEach((b) => queue.current.enqueueBase64(b));
  };

  const busy = phase === "transcribing" || phase === "thinking" || phase === "speaking";
  const phaseLabel: Record<Phase, string> = {
    idle: "",
    listening: t("listening"),
    recording: t("recording"),
    transcribing: t("transcribing"),
    thinking: t("thinking"),
    speaking: t("speaking"),
  };

  return (
    <section className="flex h-full min-h-0 flex-col rounded-3xl border border-sand bg-white/70 shadow-sm dark:border-white/10 dark:bg-white/5">
      <header className="flex items-center gap-3 border-b border-sand px-5 py-3 dark:border-white/10">
        <div className="grid h-10 w-10 place-items-center rounded-full bg-moss font-display text-lg text-paper" aria-hidden>
          {teacher?.name[0] ?? "P"}
        </div>
        <div className="min-w-0 flex-1">
          <div className="font-display text-lg leading-tight">{teacher?.name ?? "Professor"}</div>
          <div className="text-xs text-sage" aria-live="polite">
            {session.language_tag} · {phaseLabel[phase]}
          </div>
        </div>
        <label className="flex items-center gap-2 text-xs text-sage">
          <input type="checkbox" checked={showText} onChange={(e) => setShowText(e.target.checked)} />
          {t("showTranscript")}
        </label>
        <button onClick={onEnd} className="rounded-full border border-sand px-3 py-1 text-sm hover:bg-sand/60 dark:border-white/20">
          {t("endSession")}
        </button>
      </header>

      <div ref={listRef} className="min-h-0 flex-1 space-y-3 overflow-y-auto px-5 py-4" aria-live="polite">
        {lines.map((l) => (
          <div key={l.id} className={l.role === "user" ? "flex justify-end" : "flex justify-start"}>
            <div
              className={`max-w-[80%] rounded-2xl px-4 py-2 text-[15px] leading-relaxed ${
                l.role === "user" ? "rounded-br-sm bg-moss text-paper" : "rounded-bl-sm bg-sand/70 dark:bg-white/10"
              }`}
            >
              {showText || l.role === "user" ? l.text || "…" : <span className="italic text-sage">{t("hiddenText")}</span>}
            </div>
          </div>
        ))}
        {!voiceId && <p className="text-center text-xs text-sage">{t("noVoice")}</p>}
      </div>

      {error && (
        <div role="alert" className="mx-5 mb-2 rounded-xl bg-rose-50 px-3 py-2 text-sm text-rose-800 dark:bg-rose-950 dark:text-rose-200">
          {error}
        </div>
      )}

      {metrics && (
        <details className="mx-5 mb-2 text-xs text-sage">
          <summary className="cursor-pointer">{t("latency")}</summary>
          <dl className="mt-1 grid grid-cols-3 gap-x-4 gap-y-1">
            {METRIC_LABELS.filter(([k]) => metrics[k] != null).map(([k, label]) => (
              <div key={k}>
                <dt className="inline">{label}: </dt>
                <dd className="inline font-mono">
                  {String(metrics[k])}
                  {k.endsWith("_ms") ? " ms" : ""}
                </dd>
              </div>
            ))}
          </dl>
        </details>
      )}

      <footer className="flex flex-wrap items-center gap-3 border-t border-sand px-5 py-3 dark:border-white/10">
        <button
          onPointerDown={pttDown}
          onPointerUp={pttUp}
          onPointerLeave={() => phase === "recording" && pttUp()}
          onKeyDown={(e) => e.key === " " && !e.repeat && pttDown()}
          onKeyUp={(e) => e.key === " " && pttUp()}
          disabled={auto}
          aria-label={t("holdToTalk")}
          title={t("holdToTalk")}
          className={`grid h-14 w-14 shrink-0 place-items-center rounded-full bg-clay text-white transition disabled:opacity-40 ${
            phase === "recording" ? "recording-ring scale-105" : ""
          }`}
        >
          <svg viewBox="0 0 24 24" className="h-6 w-6" fill="currentColor" aria-hidden>
            <path d="M12 14a3 3 0 0 0 3-3V5a3 3 0 1 0-6 0v6a3 3 0 0 0 3 3Zm5-3a5 5 0 0 1-10 0H5a7 7 0 0 0 6 6.92V21h2v-3.08A7 7 0 0 0 19 11h-2Z" />
          </svg>
        </button>
        <form
          className="flex min-w-[200px] flex-1 gap-2"
          onSubmit={(e) => {
            e.preventDefault();
            void sendText();
          }}
        >
          <input
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder={t("typeMessage")}
            maxLength={4000}
            className="min-w-0 flex-1 rounded-full border border-sand bg-white px-4 py-2 dark:border-white/20 dark:bg-white/10"
          />
          <button disabled={busy || !input.trim()} className="rounded-full bg-moss px-4 py-2 text-paper disabled:opacity-40">
            {t("send")}
          </button>
        </form>
        <div className="flex items-center gap-2 text-xs">
          <button onClick={toggleAuto} aria-pressed={auto} className={`rounded-full border px-3 py-1 ${auto ? "border-clay bg-clay/10" : "border-sand dark:border-white/20"}`}>
            {t("autoMode")}
          </button>
          {busy && (
            <button onClick={interrupt} className="rounded-full border border-rose-300 px-3 py-1 text-rose-700 dark:text-rose-300">
              {t("interrupt")}
            </button>
          )}
          <button onClick={repeat} disabled={!lastAudio.current.length} className="rounded-full border border-sand px-3 py-1 disabled:opacity-40 dark:border-white/20">
            {t("repeat")}
          </button>
          <label className="flex items-center gap-1">
            {t("speed")}
            <select value={speed} onChange={(e) => setSpeed(Number(e.target.value))} className="rounded border border-sand bg-transparent dark:border-white/20">
              {[0.75, 0.9, 1, 1.15].map((s) => (
                <option key={s} value={s}>
                  {s}×
                </option>
              ))}
            </select>
          </label>
        </div>
      </footer>
    </section>
  );
}
