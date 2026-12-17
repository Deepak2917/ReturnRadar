import React, { useEffect, useState } from "react";
import { Check, GitCompare, Search, XCircle } from "lucide-react";
import { usePreferences } from "../hooks/usePreferences";
import { t } from "../locales/translations";
import { api } from "../services/api";

const POPULAR_COMPARE = [
  "EchoBuds S",
  "StridePro Cushion Running Shoes",
  "SuryaWash Front-Load Washing Machine 7kg",
  "VoltMax 65W GaN Charger",
];

export function ComparePage() {
  const { lang } = usePreferences();
  const [query, setQuery] = useState("EchoBuds S");
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(false);

  const runCompare = async (q: string) => {
    setLoading(true);
    try {
      const res = await api.compareSellers(q);
      setData(res);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    runCompare("EchoBuds S");
  }, []);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (query.trim()) runCompare(query.trim());
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">{t(lang, "nav_compare")} — Compare Before Buying</h1>
        <p className="text-sm text-slate-500">
          Compare price, return duration, replacement window, warranty, pickup, and exclusions across clearly labelled fictional sellers.
        </p>
      </div>

      <div className="card-elevated p-5 space-y-3">
        <form onSubmit={handleSubmit} className="flex flex-col sm:flex-row gap-3">
          <div className="relative flex-1">
            <Search className="w-4 h-4 text-slate-400 absolute left-3 top-2.5" />
            <input
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Enter product name (e.g. EchoBuds S)"
              className="w-full pl-9 pr-3 py-2 rounded-xl border border-slate-200 text-sm"
            />
          </div>
          <button type="submit" className="px-5 py-2 rounded-xl bg-teal-600 text-white text-sm font-semibold">
            <GitCompare className="w-4 h-4 inline mr-1.5" />
            Compare Sellers
          </button>
        </form>
        <div className="flex flex-wrap gap-2">
          {POPULAR_COMPARE.map((name) => (
            <button
              key={name}
              onClick={() => {
                setQuery(name);
                runCompare(name);
              }}
              className="text-xs px-3 py-1 rounded-full border border-slate-200 bg-slate-50 hover:bg-teal-50"
            >
              {name}
            </button>
          ))}
        </div>
      </div>

      {loading ? (
        <div className="h-56 rounded-2xl bg-slate-200/70 animate-pulse" />
      ) : data?.offers?.length === 0 ? (
        <div className="card-elevated p-8 text-center text-sm text-slate-500">
          No multi-seller offers matched "{data?.query}". Try EchoBuds S or StridePro Cushion Running Shoes.
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
          {(data?.offers || []).map((offer: any) => (
            <div key={offer.product_id} className="card-elevated p-5 flex flex-col justify-between space-y-4">
              <div className="space-y-3">
                <div className="flex items-start justify-between gap-2">
                  <div>
                    <span className="text-[11px] font-semibold uppercase text-teal-700">{offer.seller_type}</span>
                    <h3 className="font-bold text-base text-slate-900">{offer.seller_name}</h3>
                    <div className="text-xs text-slate-500">{offer.product_name}</div>
                  </div>
                  <div className="font-bold text-lg text-slate-900">₹{Number(offer.price_inr).toLocaleString("en-IN")}</div>
                </div>

                <div className="space-y-1.5 text-xs border-t border-slate-100 pt-3">
                  <div className="flex justify-between">
                    <span className="text-slate-500">Return Window</span>
                    <span className="font-semibold">
                      {offer.return_duration_days === null ? "Missing info" : `${offer.return_duration_days} days`}
                    </span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-slate-500">Replacement</span>
                    <span className="font-semibold">
                      {offer.replacement_duration_days === null ? "Missing info" : `${offer.replacement_duration_days} days`}
                    </span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-slate-500">Warranty</span>
                    <span className="font-semibold">
                      {offer.warranty_duration_months === null ? "Missing info" : `${offer.warranty_duration_months} months`}
                    </span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-slate-500">Doorstep Pickup</span>
                    <span className="font-semibold flex items-center gap-1">
                      {offer.pickup_available ? (
                        <Check className="w-3.5 h-3.5 text-emerald-600" />
                      ) : (
                        <XCircle className="w-3.5 h-3.5 text-rose-500" />
                      )}
                      {offer.pickup_available ? "Available" : "Drop-off / Tech"}
                    </span>
                  </div>
                </div>

                {offer.important_exclusions?.length > 0 && (
                  <div className="text-[11px] text-rose-800 bg-rose-50 rounded-lg p-2 border border-rose-100">
                    <span className="font-semibold">Key Exclusion:</span> {offer.important_exclusions[0]}
                  </div>
                )}

                {offer.missing_information?.length > 0 && (
                  <div className="text-[11px] text-amber-800 bg-amber-50 rounded-lg p-2 border border-amber-200">
                    Missing policy data: {offer.missing_information.join(", ")}
                  </div>
                )}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
