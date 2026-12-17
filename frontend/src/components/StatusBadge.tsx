import { t } from "../locales/translations";
import { LanguageCode } from "../types";

const STATUS_STYLES: Record<string, string> = {
  window_open: "bg-emerald-50 text-emerald-800 border-emerald-200",
  potentially_applicable: "bg-emerald-50 text-emerald-800 border-emerald-200",
  closing_today: "bg-amber-50 text-amber-800 border-amber-300",
  conflicting_information: "bg-amber-50 text-amber-800 border-amber-300",
  missing_information: "bg-slate-100 text-slate-700 border-slate-300",
  requires_review: "bg-amber-50 text-amber-800 border-amber-300",
  expired: "bg-rose-50 text-rose-800 border-rose-200",
  excluded_by_confirmed_condition: "bg-rose-50 text-rose-800 border-rose-200",
  unavailable: "bg-slate-100 text-slate-600 border-slate-200",
};

export function StatusBadge({ status, lang }: { status: string; lang: LanguageCode }) {
  const style = STATUS_STYLES[status] || "bg-slate-100 text-slate-700 border-slate-200";
  const label = t(lang, `status_${status}`) || status.replace(/_/g, " ");
  return (
    <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-semibold border ${style}`}>
      {label}
    </span>
  );
}
