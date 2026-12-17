import { FileText, ShieldAlert, ShieldCheck } from "lucide-react";
import { ClauseEvidence } from "../types";

const SOURCE_LANG_LABELS: Record<string, string> = {
  en: "English",
  hi: "हिन्दी (Hindi)",
  te: "తెలుగు (Telugu)",
};

export function ClauseCard({
  clause,
  variant = "default",
}: {
  clause: ClauseEvidence;
  variant?: "default" | "exception" | "alternative";
}) {
  const borderClass =
    variant === "exception"
      ? "border-rose-200 bg-rose-50/40"
      : variant === "alternative"
      ? "border-teal-200 bg-teal-50/40"
      : "border-slate-200 bg-white";

  const Icon =
    variant === "exception" ? ShieldAlert : variant === "alternative" ? ShieldCheck : FileText;

  const showLocalizedNote =
    clause.localized_summary && clause.localized_summary.trim() !== clause.content.trim();

  return (
    <div className={`rounded-xl border p-4 space-y-2 ${borderClass}`}>
      <div className="flex items-start justify-between gap-2">
        <div className="flex items-center gap-2">
          <Icon
            className={`w-4 h-4 shrink-0 ${
              variant === "exception"
                ? "text-rose-600"
                : variant === "alternative"
                ? "text-teal-700"
                : "text-slate-600"
            }`}
          />
          <h4 className="font-semibold text-sm text-slate-900">{clause.section_title}</h4>
        </div>
        <span className="text-[11px] font-mono px-2 py-0.5 rounded bg-slate-100 text-slate-700 shrink-0">
          {clause.clause_code}
        </span>
      </div>

      {showLocalizedNote && (
        <p className="text-sm font-medium text-slate-900 leading-relaxed">{clause.localized_summary}</p>
      )}

      <p className={`${showLocalizedNote ? "text-xs text-slate-600 border-l-2 border-slate-200 pl-2.5" : "text-sm text-slate-700"} leading-relaxed`}>
        {clause.content}
      </p>

      <div className="flex flex-wrap items-center gap-x-3 gap-y-1 text-xs text-slate-500 pt-1">
        <span className="px-2 py-0.5 rounded-full bg-teal-50 text-teal-800 border border-teal-200 font-semibold">
          Source Language: {SOURCE_LANG_LABELS[clause.language || "en"] || clause.language}
        </span>
        <span className="font-medium text-slate-700">{clause.document_title || clause.seller_name}</span>
        {clause.source_name && <span className="font-mono text-[11px]">{clause.source_name}</span>}
        {clause.policy_version && <span>v{clause.policy_version.replace(/^v/i, "")}</span>}
        <span>Page {clause.source_page}</span>
        <span>Seller: {clause.seller_name}</span>
        {clause.retrieval_method && (
          <span className="px-1.5 py-0.5 rounded bg-slate-100 text-slate-600">
            {clause.retrieval_method.replace(/_/g, " ")}
          </span>
        )}
      </div>
    </div>
  );
}
