import React, { useEffect, useState } from "react";
import { AlertTriangle, BookOpen, Globe2, Search, Sparkles } from "lucide-react";
import { ClauseCard } from "../components/ClauseCard";
import { usePreferences } from "../hooks/usePreferences";
import { t } from "../locales/translations";
import { api } from "../services/api";
import { ClauseEvidence, PolicyConflict } from "../types";

const LANG_BADGE: Record<string, string> = {
  en: "English",
  hi: "हिन्दी (Hindi)",
  te: "తెలుగు (Telugu)",
};

export function PoliciesPage() {
  const { lang } = usePreferences();
  const [data, setData] = useState<any>(null);
  const [conflicts, setConflicts] = useState<PolicyConflict[]>([]);
  const [clauseType, setClauseType] = useState("");
  const [seller, setSeller] = useState("");
  const [policyLang, setPolicyLang] = useState("");
  const [search, setSearch] = useState("");
  const [loading, setLoading] = useState(true);

  const [semanticQuery, setSemanticQuery] = useState("");
  const [targetLang, setTargetLang] = useState("");
  const [semanticHits, setSemanticHits] = useState<ClauseEvidence[] | null>(null);
  const [semanticLoading, setSemanticLoading] = useState(false);

  const load = async () => {
    setLoading(true);
    try {
      const params: Record<string, string> = {};
      if (clauseType) params.clause_type = clauseType;
      if (seller) params.seller_name = seller;
      if (policyLang) params.language = policyLang;
      if (search) params.search = search;
      const [polRes, confRes] = await Promise.all([
        api.getPolicies(params),
        api.detectConflicts({ seller_name: seller || undefined }),
      ]);
      setData(polRes);
      setConflicts(confRes.conflicts || []);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, [clauseType, seller, policyLang]);

  const handleCrossLingualSearch = async (e: React.FormEvent) => {
    e.preventDefault();
    if (semanticQuery.trim().length < 2) return;
    setSemanticLoading(true);
    try {
      const res = await api.searchPoliciesCrossLingual({
        query: semanticQuery.trim(),
        target_language: targetLang || undefined,
        top_k: 6,
      });
      setSemanticHits(res.results || []);
    } finally {
      setSemanticLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">{t(lang, "nav_policies")}</h1>
        <p className="text-sm text-slate-500">
          Browse original seller return, refund, replacement, warranty, exclusion, and documentation clauses in English, Hindi, and Telugu, plus cross-lingual Param 2 semantic policy search.
        </p>
      </div>

      {/* Cross-Lingual Param 2 Semantic Policy Search */}
      <div className="card-elevated p-5 space-y-3 border-teal-200 bg-teal-50/30">
        <div className="flex items-center gap-2 font-bold text-sm text-slate-900">
          <Sparkles className="w-4 h-4 text-teal-700" />
          Cross-Lingual Semantic Policy Search (BharatGen Param 2 Embedding)
        </div>
        <form onSubmit={handleCrossLingualSearch} className="flex flex-col sm:flex-row gap-3">
          <div className="relative flex-1">
            <Globe2 className="w-4 h-4 text-slate-400 absolute left-3 top-2.5" />
            <input
              type="text"
              value={semanticQuery}
              onChange={(e) => setSemanticQuery(e.target.value)}
              placeholder="Ask in Hindi, Telugu, or English to search policies across all languages..."
              className="w-full pl-9 pr-3 py-2 text-sm rounded-xl border border-slate-300 bg-white"
            />
          </div>
          <select
            value={targetLang}
            onChange={(e) => setTargetLang(e.target.value)}
            className="text-sm rounded-xl border border-slate-200 bg-white px-3 py-2"
          >
            <option value="">All Target Policy Languages</option>
            <option value="en">English Policies</option>
            <option value="hi">Hindi Policies (हिन्दी)</option>
            <option value="te">Telugu Policies (తెలుగు)</option>
          </select>
          <button
            type="submit"
            disabled={semanticLoading || semanticQuery.trim().length < 2}
            className="px-4 py-2 rounded-xl bg-teal-600 text-white text-sm font-semibold hover:bg-teal-700 disabled:opacity-50"
          >
            {semanticLoading ? t(lang, "loading") : "Search Policies"}
          </button>
        </form>

        {semanticHits !== null && (
          <div className="space-y-3 pt-2">
            <div className="flex items-center justify-between text-xs text-slate-600">
              <span>Retrieved {semanticHits.length} original policy clauses via Param 2 cosine similarity:</span>
              <button onClick={() => setSemanticHits(null)} className="text-teal-700 font-semibold underline">
                Clear Results
              </button>
            </div>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {semanticHits.map((hit) => (
                <ClauseCard
                  key={hit.clause_id}
                  clause={hit}
                  variant={hit.clause_type === "exception" ? "exception" : hit.clause_type === "warranty" ? "alternative" : "default"}
                />
              ))}
            </div>
          </div>
        )}
      </div>

      {/* Policy Conflict Detection Panel */}
      {conflicts.length > 0 && (
        <div className="card-elevated p-5 border-amber-300 bg-amber-50/40 space-y-3">
          <div className="flex items-center gap-2 font-bold text-amber-900">
            <AlertTriangle className="w-5 h-5 text-amber-600" />
            Detected Policy Conflicts ({conflicts.length}) — Review Required
          </div>
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
            {conflicts.map((cf) => (
              <div key={cf.conflict_id} className="rounded-xl border border-amber-200 bg-white p-4 space-y-2 text-xs">
                <div className="flex items-center justify-between">
                  <span className="font-bold text-slate-900">
                    {cf.seller_name} • {cf.category} ({cf.remedy_type})
                  </span>
                  <span className="px-2 py-0.5 rounded-full bg-amber-100 text-amber-900 font-semibold">
                    Precautionary: {cf.precautionary_shorter_window_days}d
                  </span>
                </div>
                <p className="font-semibold text-amber-800">{cf.detected_difference}</p>
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-2 pt-1">
                  <div className="p-2 rounded-lg bg-slate-50 border border-slate-200">
                    <div className="font-mono font-semibold text-slate-700">
                      {cf.source_a.clause_code} ({cf.source_a.policy_version})
                    </div>
                    <p className="text-slate-600 mt-1">{cf.source_a.content}</p>
                  </div>
                  <div className="p-2 rounded-lg bg-slate-50 border border-slate-200">
                    <div className="font-mono font-semibold text-slate-700">
                      {cf.source_b.clause_code} ({cf.source_b.policy_version})
                    </div>
                    <p className="text-slate-600 mt-1">{cf.source_b.content}</p>
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Filters */}
      <div className="card-elevated p-4 grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
        <div className="relative">
          <Search className="w-4 h-4 text-slate-400 absolute left-3 top-2.5" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && load()}
            placeholder="Filter clause text or ID..."
            className="w-full pl-9 pr-3 py-2 text-sm rounded-xl border border-slate-200"
          />
        </div>
        <select value={policyLang} onChange={(e) => setPolicyLang(e.target.value)} className="text-sm rounded-xl border border-slate-200 px-3 py-2">
          <option value="">All Source Languages</option>
          <option value="en">English</option>
          <option value="hi">हिन्दी (Hindi)</option>
          <option value="te">తెలుగు (Telugu)</option>
        </select>
        <select value={clauseType} onChange={(e) => setClauseType(e.target.value)} className="text-sm rounded-xl border border-slate-200 px-3 py-2">
          <option value="">All Clause Types</option>
          <option value="general_return">Return Policy</option>
          <option value="refund">Refund Policy</option>
          <option value="replacement">Replacement Policy</option>
          <option value="warranty">Warranty Policy</option>
          <option value="exception">Product Exclusions</option>
          <option value="condition">Conditions</option>
          <option value="documentation">Required Documentation</option>
          <option value="alternative_support">Seller / Alternative Support</option>
        </select>
        <select value={seller} onChange={(e) => setSeller(e.target.value)} className="text-sm rounded-xl border border-slate-200 px-3 py-2">
          <option value="">All Sellers</option>
          <option value="BazaarCart">BazaarCart</option>
          <option value="DeccanElectro">DeccanElectro</option>
          <option value="VastraMart">VastraMart</option>
          <option value="NarmadaHome">NarmadaHome</option>
          <option value="KaveriTech Direct">KaveriTech Direct</option>
          <option value="MetroLocal Retail">MetroLocal Retail</option>
          <option value="All Sellers">Standard / All Sellers</option>
        </select>
      </div>

      {/* Clauses List */}
      {loading ? (
        <div className="h-48 rounded-2xl bg-slate-200/70 animate-pulse" />
      ) : (
        <div className="space-y-3">
          <div className="text-xs font-semibold text-slate-500">
            Showing {data?.total_clauses || 0} original policy clauses across {(data?.documents || []).length} documents
          </div>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {(data?.clauses || []).map((c: any) => (
              <div
                key={c.id}
                className={`card-elevated p-4 space-y-2 ${
                  c.clause_type === "exception" ? "border-rose-200 bg-rose-50/30" : ""
                }`}
              >
                <div className="flex items-start justify-between gap-2">
                  <div className="flex items-center gap-2">
                    <BookOpen className="w-4 h-4 text-teal-700 shrink-0" />
                    <h3 className="font-bold text-sm text-slate-900">{c.section_title}</h3>
                  </div>
                  <span className="font-mono text-[11px] px-2 py-0.5 rounded bg-slate-100 text-slate-700">
                    {c.clause_code}
                  </span>
                </div>
                <p className="text-sm text-slate-700">{c.content}</p>
                <div className="flex flex-wrap gap-x-3 gap-y-1 text-[11px] text-slate-500 items-center">
                  <span className="px-2 py-0.5 rounded-full bg-teal-50 text-teal-800 border border-teal-200 font-semibold">
                    {LANG_BADGE[c.language || "en"] || c.language}
                  </span>
                  <span>Doc: {c.document_title}</span>
                  <span>{c.policy_version}</span>
                  <span>Page {c.source_page}</span>
                  <span>Seller: {c.seller_name}</span>
                  <span>Type: {c.clause_type}</span>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
