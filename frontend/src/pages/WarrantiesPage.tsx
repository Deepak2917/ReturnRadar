import { useEffect, useState } from "react";
import { Shield } from "lucide-react";
import { StatusBadge } from "../components/StatusBadge";
import { usePreferences } from "../hooks/usePreferences";
import { t } from "../locales/translations";
import { api } from "../services/api";

export function WarrantiesPage() {
  const { lang } = usePreferences();
  const [items, setItems] = useState<any[]>([]);
  const [filter, setFilter] = useState("");
  const [loading, setLoading] = useState(true);

  const load = async () => {
    setLoading(true);
    try {
      const res = await api.getWarranties(filter || undefined);
      setItems(res.items || []);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, [filter]);

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">{t(lang, "nav_warranties")}</h1>
          <p className="text-sm text-slate-500">Track start dates, expiry dates, providers, and service contacts across all purchases.</p>
        </div>
        <div className="flex flex-wrap gap-2">
          {[
            { id: "", label: "All" },
            { id: "active", label: "Active" },
            { id: "expiring", label: "Expiring Soon (≤30d)" },
            { id: "expired", label: "Expired" },
          ].map((f) => (
            <button
              key={f.id}
              onClick={() => setFilter(f.id)}
              className={`px-3 py-1.5 rounded-xl text-xs font-semibold border ${
                filter === f.id
                  ? "bg-teal-600 text-white border-teal-600"
                  : "bg-white text-slate-700 border-slate-200 hover:bg-slate-50"
              }`}
            >
              {f.label}
            </button>
          ))}
        </div>
      </div>

      {loading ? (
        <div className="h-56 rounded-2xl bg-slate-200/70 animate-pulse" />
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {items.map((w) => (
            <div key={w.purchase_id} className="card-elevated p-5 space-y-3">
              <div className="flex items-start justify-between gap-2">
                <div className="flex items-center gap-2">
                  <Shield className="w-4 h-4 text-teal-700 shrink-0" />
                  <div>
                    <h3 className="font-bold text-sm text-slate-900">{w.product_name}</h3>
                    <div className="text-xs text-slate-500">{w.warranty_provider}</div>
                  </div>
                </div>
                <StatusBadge status={w.status} lang={lang} />
              </div>

              <div className="text-xs space-y-1 text-slate-600 border-t border-slate-100 pt-2">
                <div>Purchase Date: {w.purchase_date || "N/A"}</div>
                <div>Warranty Start: {w.warranty_start_date || "Missing"}</div>
                <div>Warranty Expiry: {w.warranty_expiry_date || "N/A"}</div>
                <div>
                  Remaining:{" "}
                  <span className="font-semibold text-slate-900">
                    {w.days_remaining !== null
                      ? w.days_remaining >= 0
                        ? `${w.days_remaining} days`
                        : `Expired ${Math.abs(w.days_remaining)}d ago`
                      : "Unknown"}
                  </span>
                </div>
                <div>Invoice Ref: {w.invoice_reference || "—"}</div>
              </div>

              {w.service_contact?.phone && (
                <div className="text-[11px] bg-slate-50 rounded-lg p-2 text-slate-600 border border-slate-200">
                  Service: {w.service_contact.phone} • {w.service_contact.email}
                </div>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
