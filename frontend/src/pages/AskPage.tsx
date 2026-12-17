import React, { useEffect, useRef, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { AlertCircle, CheckCircle2, Globe2, HelpCircle, Search, ShieldAlert, Sparkles } from "lucide-react";
import { ClauseCard } from "../components/ClauseCard";
import { StatusBadge } from "../components/StatusBadge";
import { usePreferences } from "../hooks/usePreferences";
import { t } from "../locales/translations";
import { api } from "../services/api";
import { LanguageCode, PreferenceLanguage, SearchResponse } from "../types";

const SAMPLE_QUERIES = [
  { label: "Telugu (Defect)", query: "నా ఇయర్‌బడ్స్‌లో ఒక వైపు పనిచేయడం లేదు. రీప్లేస్‌మెంట్ వస్తుందా?" },
  { label: "Telugu (Shoes)", query: "నా షూస్ సైజు సరిపోవడం లేదు" },
  { label: "Hindi (Defect)", query: "मेरे ईयरबड्स की बाईं तरफ से आवाज़ नहीं आ रही है। क्या मैं इन्हें बदल सकता हूँ?" },
  { label: "Mixed (Hinglish)", query: "Mera EchoBuds S left side kaam nahi kar raha, replacement milega kya?" },
  { label: "English (Opened Preference)", query: "I opened my earbuds but I do not like the sound quality." },
  { label: "English (Expired Rep + Warranty)", query: "My washing machine stopped working after three months." },
];

const LANG_NAMES: Record<LanguageCode, string> = {
  en: "English",
  hi: "हिन्दी (Hindi)",
  te: "తెలుగు (Telugu)",
};

export function AskPage() {
  const { prefLang, lang } = usePreferences();
  const [searchParams] = useSearchParams();
  const [query, setQuery] = useState(searchParams.get("q") || "");
  const [mode, setMode] = useState<"param2_exception_aware" | "param2_semantic" | "keyword_baseline">(
    "param2_exception_aware"
  );
  const [selectedPurchaseId, setSelectedPurchaseId] = useState<number | null>(null);
  const [confirmed, setConfirmed] = useState<Record<string, boolean>>({});
  const [result, setResult] = useState<SearchResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const prevPrefLang = useRef<PreferenceLanguage>(prefLang);

  const runSearch = async (
    overrideQuery?: string,
    overridePurchaseId?: number | null,
    overrideConfirmed?: Record<string, boolean>,
    overrideMode?: "param2_exception_aware" | "param2_semantic" | "keyword_baseline",
    overridePrefLang?: PreferenceLanguage
  ) => {
    const q = (overrideQuery ?? query).trim();
    if (q.length < 2) return;
    setLoading(true);
    setError(null);
    try {
      const res = await api.search({
        query: q,
        selected_purchase_id: overridePurchaseId !== undefined ? overridePurchaseId : selectedPurchaseId,
        confirmed_conditions: overrideConfirmed ?? confirmed,
        mode: overrideMode ?? mode,
        language: overridePrefLang ?? prefLang,
      });
      setResult(res);
    } catch (err: any) {
      setError(err.message || "Search failed");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    const initial = searchParams.get("q");
    if (initial) {
      setQuery(initial);
      runSearch(initial, null, {});
    }
  }, []);

  // Re-evaluate response language immediately when user switches the global language dropdown
  useEffect(() => {
    if (prevPrefLang.current !== prefLang) {
      prevPrefLang.current = prefLang;
      if (result && query.trim().length >= 2) {
        runSearch(query, selectedPurchaseId, confirmed, mode, prefLang);
      }
    }
  }, [prefLang]);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    setSelectedPurchaseId(null);
    setConfirmed({});
    runSearch(query, null, {});
  };

  const rLang: LanguageCode = result?.response_language || lang;

  const handleConfirmCondition = async (key: string, value: boolean) => {
    const next = { ...confirmed, [key]: value };
    setConfirmed(next);
    if (result?.selected_purchase && result.issue_match) {
      setLoading(true);
      try {
        const preservedLang = prefLang === "auto" ? rLang : prefLang;
        const assessed = await api.assess({
          purchase_id: result.selected_purchase.id,
          issue_category: result.issue_match.issue_category,
          confirmed_conditions: next,
          query,
          language: preservedLang,
        });
        setResult((prev) =>
          prev
            ? {
                ...prev,
                response_language: assessed.response_language || prev.response_language,
                detected_language: assessed.detected_language || prev.detected_language,
                language_source: assessed.language_source || prev.language_source,
                assessment: assessed.assessment,
                selected_purchase: assessed.purchase,
              }
            : prev
        );
      } finally {
        setLoading(false);
      }
    }
  };

  return (
    <div className="space-y-6">
      {/* Query Panel */}
      <div className="card-elevated p-6 space-y-4">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-3">
          <div>
            <h1 className="text-xl font-bold text-slate-900">{t(rLang, "askTitle")}</h1>
            <p className="text-sm text-slate-600 mt-1">{t(rLang, "askSubtitle")}</p>
          </div>
          <select
            value={mode}
            onChange={(e) => setMode(e.target.value as any)}
            aria-label="Retrieval Mode"
            className="text-xs font-semibold rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-slate-700"
          >
            <option value="param2_exception_aware">Param 2 + Exception-Aware (Primary)</option>
            <option value="param2_semantic">Param 2 Semantic Only</option>
            <option value="keyword_baseline">Deterministic Keyword Baseline</option>
          </select>
        </div>

        <form onSubmit={handleSubmit} className="flex flex-col sm:flex-row gap-3">
          <div className="relative flex-1">
            <Search className="w-4 h-4 text-slate-400 absolute left-3.5 top-3.5" />
            <input
              type="text"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder={t(rLang, "askPlaceholder")}
              className="w-full pl-10 pr-4 py-2.5 rounded-xl border border-slate-300 bg-white text-sm focus:outline-none focus:ring-2 focus:ring-teal-500/30 focus:border-teal-600"
            />
          </div>
          <button
            type="submit"
            disabled={loading || query.trim().length < 2}
            className="px-5 py-2.5 rounded-xl bg-teal-600 hover:bg-teal-700 disabled:opacity-50 text-white font-semibold text-sm shrink-0"
          >
            {loading ? t(rLang, "loading") : t(rLang, "searchButton")}
          </button>
        </form>

        <div className="flex flex-wrap gap-2">
          {SAMPLE_QUERIES.map((s) => (
            <button
              key={s.label}
              type="button"
              onClick={() => {
                setQuery(s.query);
                setSelectedPurchaseId(null);
                setConfirmed({});
                runSearch(s.query, null, {});
              }}
              className="text-xs px-3 py-1.5 rounded-full border border-slate-200 bg-slate-50 hover:bg-teal-50 hover:border-teal-300 text-slate-700"
            >
              <span className="font-semibold">{s.label}:</span> {s.query.slice(0, 38)}
              {s.query.length > 38 ? "..." : ""}
            </button>
          ))}
        </div>
      </div>

      {error && (
        <div className="card-elevated p-4 border-rose-200 bg-rose-50 text-rose-800 text-sm flex items-center justify-between">
          <span>{error}</span>
          <button onClick={() => runSearch()} className="underline font-semibold">
            {t(rLang, "retry")}
          </button>
        </div>
      )}

      {/* Language Detection Pill */}
      {result && result.response_language && (
        <div className="flex flex-wrap items-center gap-2 text-xs text-slate-600">
          <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-white border border-slate-200 font-medium">
            <Globe2 className="w-3.5 h-3.5 text-teal-600" />
            {result.language_source === "manual_override" ? t(rLang, "manualLangLabel") : t(rLang, "detectedLangLabel")}:{" "}
            <strong className="text-slate-900">{LANG_NAMES[result.response_language]}</strong>
            {result.is_mixed ? " (Mixed)" : ""}
          </span>
        </div>
      )}

      {/* Live API Unavailable Honest Banner */}
      {result?.status === "live_api_unavailable" && (
        <div className="card-elevated p-5 border-amber-300 bg-amber-50/60 space-y-3">
          <div className="flex items-start gap-3">
            <AlertCircle className="w-5 h-5 text-amber-700 shrink-0 mt-0.5" />
            <div className="space-y-1">
              <h3 className="font-bold text-slate-900">Live BharatGen Param 2 Embedding API Unavailable</h3>
              <p className="text-sm text-slate-700">{result.message}</p>
              <p className="text-xs text-slate-600">
                Per strict competition rules, ReturnRadar never fabricates embeddings or substitutes another AI model.
                For deterministic English/token testing before API credentials are active, you can switch the selector above to{" "}
                <button
                  onClick={() => {
                    setMode("keyword_baseline");
                    runSearch(query, null, {}, "keyword_baseline");
                  }}
                  className="font-semibold text-teal-800 underline"
                >
                  Deterministic Keyword Baseline
                </button>
                .
              </p>
            </div>
          </div>
        </div>
      )}

      {result?.status === "no_match" && (
        <div className="card-elevated p-8 text-center space-y-2">
          <HelpCircle className="w-8 h-8 text-slate-400 mx-auto" />
          <h3 className="font-bold text-slate-900">{t(rLang, "noMatchHeading")}</h3>
          <p className="text-sm text-slate-600 max-w-lg mx-auto">{result.message}</p>
        </div>
      )}

      {/* Main Retrieval & Deterministic Result */}
      {result?.status === "ok" && result.selected_purchase && result.assessment && (
        <div className="space-y-6">
          {/* Ambiguous Product Selector */}
          {result.candidate_purchases.length > 1 && (
            <div className="card-elevated p-4 space-y-3">
              <div className="flex items-center justify-between">
                <span className="text-xs font-bold uppercase tracking-wider text-slate-500">
                  {result.ambiguous_message || (result.ambiguous_products ? "Multiple Similar Purchases Found — Select Exact Item" : "Candidate Matches")}
                </span>
              </div>
              <div className="grid grid-cols-1 sm:grid-cols-3 lg:grid-cols-5 gap-2.5">
                {result.candidate_purchases.slice(0, 5).map((c) => {
                  const isSel = c.purchase.id === result.selected_purchase?.id;
                  return (
                    <button
                      key={c.purchase.id}
                      onClick={() => {
                        setSelectedPurchaseId(c.purchase.id);
                        runSearch(query, c.purchase.id, confirmed);
                      }}
                      className={`text-left p-3 rounded-xl border transition ${
                        isSel ? "border-teal-600 bg-teal-50/70" : "border-slate-200 bg-white hover:border-slate-300"
                      }`}
                    >
                      <div className="font-semibold text-sm text-slate-900">{c.purchase.product_name}</div>
                      <div className="text-xs text-slate-500">
                        {c.purchase.seller_name} • ₹{Number(c.purchase.purchase_amount).toLocaleString("en-IN")}
                      </div>
                    </button>
                  );
                })}
              </div>
            </div>
          )}

          {/* Purchase & Assessment Summary */}
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            <div className="lg:col-span-2 card-elevated p-5 space-y-4">
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div>
                  <span className="text-xs font-semibold uppercase tracking-wider text-teal-700">
                    {result.assessment.localized_issue_label || result.issue_match?.issue_category.replace(/_/g, " ")}
                  </span>
                  <h2 className="text-xl font-bold text-slate-900 mt-0.5">{result.selected_purchase.product_name}</h2>
                  <p className="text-sm text-slate-500">
                    {result.selected_purchase.seller_name} • Delivered {result.selected_purchase.delivery_date || "N/A"} • ₹
                    {Number(result.selected_purchase.purchase_amount).toLocaleString("en-IN")}
                  </p>
                </div>
                <StatusBadge status={result.assessment.overall_status} lang={rLang} />
              </div>

              {/* Localized Direct Answer & Recommendation */}
              {result.assessment.answer_summary && (
                <div className="rounded-xl border border-teal-200 bg-teal-50/60 p-4 space-y-2">
                  <p className="text-sm font-semibold text-slate-900 leading-relaxed">
                    {result.assessment.answer_summary}
                  </p>
                  {result.assessment.recommendation_text && (
                    <p className="text-xs text-slate-700">
                      <strong className="text-teal-900">{t(rLang, "recommendedAction")}:</strong>{" "}
                      {result.assessment.recommendation_text}
                    </p>
                  )}
                </div>
              )}

              {/* Three Deterministic Windows */}
              <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
                {(["return", "replacement", "warranty"] as const).map((wKey) => {
                  const w = result.assessment!.windows[wKey];
                  return (
                    <div key={wKey} className="rounded-xl border border-slate-200 p-3 bg-slate-50/50 space-y-1.5">
                      <div className="flex flex-wrap items-center justify-between gap-1">
                        <span className="text-xs font-bold uppercase text-slate-600">
                          {w.localized_window_name || wKey}
                        </span>
                        <StatusBadge status={w.status} lang={rLang} />
                      </div>
                      <div className="text-sm font-semibold text-slate-900">
                        {w.deadline_date ? w.deadline_date : w.localized_status || w.status}
                      </div>
                      <div className="text-xs text-slate-600">
                        {w.localized_explanation || w.notes}
                      </div>
                    </div>
                  );
                })}
              </div>

              {/* Triggered Exclusions */}
              {result.assessment.triggered_exclusions.length > 0 && (
                <div className="rounded-xl border border-rose-200 bg-rose-50 p-4 space-y-2">
                  <div className="flex items-center gap-2 text-rose-800 font-bold text-sm">
                    <ShieldAlert className="w-4 h-4" />
                    {t(rLang, "exclusionTriggeredHeader")}
                  </div>
                  {result.assessment.triggered_exclusions.map((ex) => (
                    <div key={ex.clause_code} className="space-y-1">
                      <div className="text-sm font-medium text-rose-950">
                        <span className="font-mono text-xs bg-rose-100 px-1.5 py-0.5 rounded mr-2">{ex.clause_code}</span>
                        {ex.localized_explanation || ex.content}
                      </div>
                      {ex.localized_explanation && ex.localized_explanation !== ex.content && (
                        <div className="text-xs text-rose-800/80 pl-2 border-l-2 border-rose-200">{ex.content}</div>
                      )}
                    </div>
                  ))}
                </div>
              )}

              {/* Policy Conflicts */}
              {result.assessment.conflicts_detected.length > 0 && (
                <div className="rounded-xl border border-amber-200 bg-amber-50 p-4 space-y-1.5">
                  <div className="font-bold text-sm text-amber-900">
                    {t(rLang, "policyConflictHeader")} ({result.assessment.conflicts_detected.length})
                  </div>
                  {result.assessment.conflicts_detected.map((cf) => (
                    <p key={cf.conflict_id} className="text-xs text-amber-900 leading-relaxed">
                      {cf.localized_explanation ||
                        `${cf.detected_difference} (${cf.source_a.clause_code} vs ${cf.source_b.clause_code}).`}
                    </p>
                  ))}
                </div>
              )}

              {/* Alternative Options */}
              {result.assessment.alternative_options.length > 0 && (
                <div className="rounded-xl border border-slate-200 bg-slate-50/70 p-4 space-y-2">
                  <div className="font-bold text-xs uppercase tracking-wider text-slate-600">
                    {t(rLang, "alternativeOptionsHeading")}
                  </div>
                  {result.assessment.alternative_options.slice(0, 2).map((alt, i) => (
                    <div key={`${alt.route}-${i}`} className="text-xs text-slate-700">
                      <strong className="text-slate-900">{alt.localized_title || alt.title}:</strong>{" "}
                      {alt.localized_details || alt.details}
                    </div>
                  ))}
                </div>
              )}

              <p className="text-xs text-slate-500">{result.assessment.disclaimer}</p>
            </div>

            {/* Clarification Panel */}
            <div className="card-elevated p-5 space-y-4">
              <div className="flex items-center gap-2">
                <Sparkles className="w-4 h-4 text-teal-600" />
                <h3 className="font-bold text-sm text-slate-900">{t(rLang, "clarifyTitle")}</h3>
              </div>

              {result.assessment.missing_conditions.length === 0 ? (
                <div className="text-sm text-emerald-700 flex items-center gap-2">
                  <CheckCircle2 className="w-4 h-4" />
                  {t(rLang, "allConfirmed")}
                </div>
              ) : (
                <div className="space-y-3">
                  {result.assessment.missing_conditions.map((mc) => {
                    const qText =
                      mc.question || (rLang === "te" ? mc.question_te : rLang === "hi" ? mc.question_hi : mc.question_en);
                    const yesLabel = mc.yes_label || t(rLang, "yes");
                    const noLabel = mc.no_label || t(rLang, "no");
                    return (
                      <div key={mc.key} className="p-3 rounded-xl border border-slate-200 bg-slate-50 space-y-2">
                        <div className="text-xs font-medium text-slate-800">{qText}</div>
                        <div className="flex gap-2">
                          <button
                            onClick={() => handleConfirmCondition(mc.key, true)}
                            className={`flex-1 py-1.5 rounded-lg text-xs font-semibold border ${
                              confirmed[mc.key] === true
                                ? "bg-teal-600 text-white border-teal-600"
                                : "bg-white text-slate-700 border-slate-200 hover:bg-slate-100"
                            }`}
                          >
                            {yesLabel}
                          </button>
                          <button
                            onClick={() => handleConfirmCondition(mc.key, false)}
                            className={`flex-1 py-1.5 rounded-lg text-xs font-semibold border ${
                              confirmed[mc.key] === false
                                ? "bg-teal-600 text-white border-teal-600"
                                : "bg-white text-slate-700 border-slate-200 hover:bg-slate-100"
                            }`}
                          >
                            {noLabel}
                          </button>
                        </div>
                      </div>
                    );
                  })}
                </div>
              )}

              {Object.keys(confirmed).length > 0 && (
                <div className="pt-2 border-t border-slate-100 space-y-1">
                  <div className="text-xs font-semibold text-slate-500">{t(rLang, "confirmedFacts")}:</div>
                  {Object.entries(confirmed).map(([k, v]) => (
                    <div key={k} className="text-xs flex justify-between text-slate-700">
                      <span>{k.replace(/_/g, " ")}</span>
                      <span className="font-semibold">{v ? t(rLang, "yes") : t(rLang, "no")}</span>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>

          {/* 4-Channel Evidence View */}
          <div className="space-y-3">
            <div className="text-xs text-slate-500 italic">{t(rLang, "originalEvidenceNotice")}</div>
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
              <div className="space-y-3">
                <h3 className="font-bold text-sm text-slate-900">{t(rLang, "generalClauses")}</h3>
                {result.channels.general.length === 0 ? (
                  <p className="text-xs text-slate-500">—</p>
                ) : (
                  result.channels.general.map((c) => <ClauseCard key={c.clause_id} clause={c} />)
                )}

                <h3 className="font-bold text-sm text-slate-900 pt-2">{t(rLang, "conditionClauses")}</h3>
                {result.channels.conditions.length === 0 ? (
                  <p className="text-xs text-slate-500">—</p>
                ) : (
                  result.channels.conditions.map((c) => <ClauseCard key={c.clause_id} clause={c} />)
                )}
              </div>

              <div className="space-y-3">
                <h3 className="font-bold text-sm text-rose-800">{t(rLang, "exceptionClauses")}</h3>
                {result.channels.exceptions.length === 0 ? (
                  <p className="text-xs text-slate-500">—</p>
                ) : (
                  result.channels.exceptions.map((c) => (
                    <ClauseCard key={c.clause_id} clause={c} variant="exception" />
                  ))
                )}

                <h3 className="font-bold text-sm text-teal-800 pt-2">{t(rLang, "alternativeClauses")}</h3>
                {result.channels.alternatives.length === 0 ? (
                  <p className="text-xs text-slate-500">—</p>
                ) : (
                  result.channels.alternatives.map((c) => (
                    <ClauseCard key={c.clause_id} clause={c} variant="alternative" />
                  ))
                )}
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
