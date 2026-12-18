import { useEffect, useMemo, useState } from "react";
import { StatusPanel } from "./components/StatusPanel";
import { ConversationView } from "./features/conversation/ConversationView";
import { translator, type UiLang } from "./i18n";
import { api, type Language, type Session, type SystemStatus, type Teacher } from "./services/api";

const LEVELS = ["A0", "A1", "A2", "B1", "B2", "C1", "C2"];

export default function App() {
  const [uiLang, setUiLang] = useState<UiLang>(() => (localStorage.getItem("ls.ui") as UiLang) || "pt-PT");
  const [dark, setDark] = useState(() => localStorage.getItem("ls.dark") === "1");
  const t = useMemo(() => translator(uiLang), [uiLang]);
  const [status, setStatus] = useState<SystemStatus | null>(null);
  const [langs, setLangs] = useState<Language[]>([]);
  const [tag, setTag] = useState("es-ES");
  const [level, setLevel] = useState("A1");
  const [teachers, setTeachers] = useState<Teacher[]>([]);
  const [teacherId, setTeacherId] = useState<number | null>(null);
  const [session, setSession] = useState<Session | null>(null);
  const [backendDown, setBackendDown] = useState(false);
  const [err, setErr] = useState<string | null>(null);

  useEffect(() => {
    localStorage.setItem("ls.ui", uiLang);
    document.documentElement.lang = uiLang;
  }, [uiLang]);
  useEffect(() => {
    localStorage.setItem("ls.dark", dark ? "1" : "0");
    document.documentElement.classList.toggle("dark", dark);
  }, [dark]);

  useEffect(() => {
    Promise.all([api.status(), api.languages()])
      .then(([s, l]) => {
        setStatus(s);
        setLangs(l);
      })
      .catch(() => setBackendDown(true));
  }, []);

  useEffect(() => {
    api
      .teachers(tag)
      .then((ts) => {
        setTeachers(ts);
        setTeacherId(ts.find((x) => x.language_tag === tag)?.id ?? ts[0]?.id ?? null);
      })
      .catch(() => setTeachers([]));
  }, [tag]);

  const variant = langs.flatMap((l) => l.variants).find((v) => v.tag === tag);
  const teacher = teachers.find((x) => x.id === teacherId) ?? null;
  const installedVoices = [...(variant?.runtime.tts_exact_variant ?? []), ...(variant?.runtime.tts_same_language ?? [])];
  const voiceId =
    teacher?.voice_id && installedVoices.includes(teacher.voice_id) ? teacher.voice_id : (installedVoices[0] ?? null);

  const start = async () => {
    setErr(null);
    try {
      setSession(await api.createSession({ language_tag: tag, level, mode: "text", teacher_id: teacherId }));
    } catch (e) {
      setErr((e as Error).message);
    }
  };
  const end = async () => {
    if (session) await api.endSession(session.id).catch(() => undefined);
    setSession(null);
  };

  return (
    <div className="mx-auto flex h-full max-w-6xl flex-col gap-4 p-4 md:p-6">
      <header className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="font-display text-3xl tracking-tight text-moss dark:text-[#cfe0d6]">{t("appName")}</h1>
          <p className="text-sm text-sage">{t("tagline")}</p>
        </div>
        <div className="flex items-center gap-2 text-sm">
          <label className="sr-only" htmlFor="ui-lang">
            {t("interfaceLanguage")}
          </label>
          <select id="ui-lang" value={uiLang} onChange={(e) => setUiLang(e.target.value as UiLang)} className="rounded-full border border-sand bg-transparent px-3 py-1 dark:border-white/20">
            <option value="pt-PT">Português (PT)</option>
            <option value="en">English</option>
          </select>
          <button onClick={() => setDark(!dark)} aria-pressed={dark} className="rounded-full border border-sand px-3 py-1 dark:border-white/20">
            {dark ? "☀" : "☾"}
          </button>
        </div>
      </header>

      {backendDown && (
        <div role="alert" className="rounded-2xl bg-amber-100 p-4 text-amber-900">
          {t("backendDown")}
        </div>
      )}

      <div className="grid min-h-0 flex-1 gap-4 md:grid-cols-[280px_1fr]">
        <aside className="space-y-4">
          <section className="space-y-3 rounded-2xl border border-sand bg-white/60 p-4 dark:border-white/10 dark:bg-white/5">
            <label className="block text-sm">
              <span className="mb-1 block text-xs font-semibold uppercase tracking-wider text-sage">{t("language")}</span>
              <select value={tag} onChange={(e) => setTag(e.target.value)} disabled={!!session} className="w-full rounded-lg border border-sand bg-transparent px-2 py-1.5 dark:border-white/20">
                {langs
                  .filter((l) => l.priority)
                  .flatMap((l) =>
                    l.variants.map((v) => (
                      <option key={v.tag} value={v.tag}>
                        {l.endonym} · {v.name_pt}
                      </option>
                    )),
                  )}
              </select>
            </label>
            <label className="block text-sm">
              <span className="mb-1 block text-xs font-semibold uppercase tracking-wider text-sage">{t("level")}</span>
              <select value={level} onChange={(e) => setLevel(e.target.value)} disabled={!!session} className="w-full rounded-lg border border-sand bg-transparent px-2 py-1.5 dark:border-white/20">
                {LEVELS.map((l) => (
                  <option key={l}>{l}</option>
                ))}
              </select>
            </label>
            <label className="block text-sm">
              <span className="mb-1 block text-xs font-semibold uppercase tracking-wider text-sage">{t("teacher")}</span>
              <select value={teacherId ?? ""} onChange={(e) => setTeacherId(Number(e.target.value))} disabled={!!session} className="w-full rounded-lg border border-sand bg-transparent px-2 py-1.5 dark:border-white/20">
                {teachers.map((x) => (
                  <option key={x.id} value={x.id}>
                    {x.name}
                  </option>
                ))}
              </select>
            </label>
            {!session && (
              <button onClick={start} disabled={backendDown} className="w-full rounded-full bg-moss py-2 text-paper disabled:opacity-40">
                {t("startSession")}
              </button>
            )}
            {err && <p className="text-sm text-rose-700">{err}</p>}
          </section>
          <StatusPanel status={status} t={t} />
        </aside>

        <main className="min-h-[60vh] md:min-h-0">
          {session ? (
            <ConversationView key={session.id} session={session} teacher={teacher} voiceId={voiceId} t={t} onEnd={end} />
          ) : (
            <div className="grid h-full place-items-center rounded-3xl border border-dashed border-sand p-8 text-center text-sage dark:border-white/10">
              <p className="max-w-sm font-display text-xl">{t("tagline")}</p>
            </div>
          )}
        </main>
      </div>
    </div>
  );
}
