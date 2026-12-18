import { readSSE } from "./sse";

export type ProviderInfo = {
  provider: string;
  status: "available" | "not_installed" | "unreachable" | "error";
  detail: string;
  models: string[];
  selected_model?: string;
  selected_installed?: boolean;
};
export type SystemStatus = { llm: ProviderInfo; stt: ProviderInfo; tts: ProviderInfo; vad: ProviderInfo };
export type Variant = {
  tag: string;
  name_pt: string;
  runtime: { stt: boolean; tts_exact_variant: string[]; tts_same_language: string[] };
};
export type Language = { code: string; name_pt: string; endonym: string; priority: boolean; variants: Variant[] };
export type Teacher = { id: number; name: string; language_tag: string; style: string; voice_id: string | null };
export type Session = { id: number; language_tag: string; mode: string; state: string };
export type Metrics = Record<string, number | string | null | string[]>;
export type TurnEvent =
  | { type: "state"; state: string }
  | { type: "transcript"; text: string; language: string | null; language_probability: number | null }
  | { type: "token"; text: string }
  | { type: "audio"; seq: number; text: string; wav_b64: string }
  | { type: "metrics"; metrics: Metrics }
  | { type: "done"; message_id: number; text: string }
  | { type: "no_speech"; message: string }
  | { type: "error"; message: string };

async function json<T>(resp: Response): Promise<T> {
  if (!resp.ok) {
    let detail = resp.statusText;
    try {
      detail = (await resp.json()).detail ?? detail;
    } catch {
      /* corpo não-JSON */
    }
    throw new Error(`${resp.status}: ${detail}`);
  }
  return resp.json() as Promise<T>;
}

export const api = {
  status: () => fetch("/api/system/status").then((r) => json<SystemStatus>(r)),
  languages: () => fetch("/api/languages").then((r) => json<Language[]>(r)),
  teachers: (lang: string) => fetch(`/api/teachers?language=${encodeURIComponent(lang)}`).then((r) => json<Teacher[]>(r)),
  createSession: (body: { language_tag: string; level: string; mode: string; teacher_id: number | null }) =>
    fetch("/api/sessions", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) }).then(
      (r) => json<Session>(r),
    ),
  endSession: (id: number) => fetch(`/api/sessions/${id}/end`, { method: "POST" }).then((r) => json<Session>(r)),

  async *sendText(sessionId: number, text: string, signal: AbortSignal): AsyncGenerator<TurnEvent> {
    const r = await fetch(`/api/sessions/${sessionId}/messages`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text }),
      signal,
    });
    if (!r.ok) await json(r);
    yield* readSSE<TurnEvent>(r);
  },

  async *sendVoice(sessionId: number, audio: Blob, voiceId: string | null, speed: number, signal: AbortSignal) {
    const fd = new FormData();
    fd.append("audio", audio, "turn" + (audio.type.includes("mp4") ? ".mp4" : ".webm"));
    if (voiceId) fd.append("voice_id", voiceId);
    fd.append("speed", String(speed));
    const r = await fetch(`/api/sessions/${sessionId}/voice-turn`, { method: "POST", body: fd, signal });
    if (!r.ok) await json(r);
    yield* readSSE<TurnEvent>(r);
  },
};
