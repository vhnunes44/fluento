import type { ProviderInfo, SystemStatus } from "../services/api";
import type { MessageKey } from "../i18n";

const tone: Record<ProviderInfo["status"], string> = {
  available: "bg-emerald-600",
  not_installed: "bg-amber-500",
  unreachable: "bg-rose-600",
  error: "bg-rose-600",
};

export function StatusPanel({ status, t }: { status: SystemStatus | null; t: (k: MessageKey) => string }) {
  if (!status) return null;
  const rows: [MessageKey, ProviderInfo][] = [
    ["llm", status.llm],
    ["stt", status.stt],
    ["tts", status.tts],
    ["vad", status.vad],
  ];
  return (
    <section aria-labelledby="status-h" className="rounded-2xl border border-sand bg-white/60 p-4 dark:border-white/10 dark:bg-white/5">
      <h2 id="status-h" className="mb-3 text-xs font-semibold uppercase tracking-wider text-sage">
        {t("systemStatus")}
      </h2>
      <ul className="space-y-2 text-sm">
        {rows.map(([key, p]) => (
          <li key={key} className="flex items-start gap-2">
            <span className={`mt-1.5 h-2 w-2 shrink-0 rounded-full ${tone[p.status]}`} aria-hidden />
            <div className="min-w-0">
              <div className="font-medium">
                {t(key)} <span className="font-normal text-sage">· {t(`status_${p.status}` as MessageKey)}</span>
              </div>
              <div className="truncate text-xs text-sage" title={p.detail}>
                {p.selected_model ? `${p.selected_model}${p.selected_installed === false ? " (não instalado)" : ""} · ` : ""}
                {p.detail}
              </div>
            </div>
          </li>
        ))}
      </ul>
    </section>
  );
}
