import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Eye, Plus, Search, Trash2, X } from "lucide-react";
import { StatusBadge } from "../components/StatusBadge";
import { usePreferences } from "../hooks/usePreferences";
import { t } from "../locales/translations";
import { api } from "../services/api";
import { PurchaseItem } from "../types";

export function PurchasesPage() {
  const { lang } = usePreferences();
  const [items, setItems] = useState<PurchaseItem[]>([]);
  const [search, setSearch] = useState("");
  const [category, setCategory] = useState("");
  const [seller, setSeller] = useState("");
  const [warrantyStatus, setWarrantyStatus] = useState("");
  const [sortBy, setSortBy] = useState("recent");
  const [selectedDetail, setSelectedDetail] = useState<any>(null);
  const [loading, setLoading] = useState(true);

  const load = async () => {
    setLoading(true);
    try {
      const params: Record<string, string> = { sort_by: sortBy };
      if (search) params.search = search;
      if (category) params.category = category;
      if (seller) params.seller = seller;
      if (warrantyStatus) params.warranty_status = warrantyStatus;
      const res = await api.getPurchases(params);
      setItems(res.items);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, [category, seller, warrantyStatus, sortBy]);

  const handleDelete = async (id: number, name: string) => {
    if (!window.confirm(`Delete purchase "${name}"?`)) return;
    await api.deletePurchase(id);
    load();
  };

  const openDetail = async (id: number) => {
    const detail = await api.getPurchase(id);
    setSelectedDetail(detail);
  };

  return (
    <div className="space-y-5">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">{t(lang, "nav_purchases")}</h1>
          <p className="text-sm text-slate-500">{items.length} recorded items</p>
        </div>
        <Link
          to="/add"
          className="inline-flex items-center gap-2 px-4 py-2 rounded-xl bg-teal-600 text-white text-sm font-semibold hover:bg-teal-700"
        >
          <Plus className="w-4 h-4" />
          {t(lang, "nav_add")}
        </Link>
      </div>

      {/* Filters */}
      <div className="card-elevated p-4 grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-3">
        <div className="relative lg:col-span-2">
          <Search className="w-4 h-4 text-slate-400 absolute left-3 top-2.5" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && load()}
            placeholder="Search product, brand, invoice..."
            className="w-full pl-9 pr-3 py-2 text-sm rounded-xl border border-slate-200"
          />
        </div>
        <select value={category} onChange={(e) => setCategory(e.target.value)} className="text-sm rounded-xl border border-slate-200 px-3 py-2">
          <option value="">All Categories</option>
          <option value="Electronics">Electronics</option>
          <option value="Footwear">Footwear</option>
          <option value="Clothing">Clothing</option>
          <option value="Home appliances">Home appliances</option>
          <option value="Furniture">Furniture</option>
          <option value="Accessories">Accessories</option>
        </select>
        <select value={warrantyStatus} onChange={(e) => setWarrantyStatus(e.target.value)} className="text-sm rounded-xl border border-slate-200 px-3 py-2">
          <option value="">All Warranty States</option>
          <option value="window_open">Warranty Active</option>
          <option value="expired">Warranty Expired</option>
          <option value="missing_information">Missing Warranty Info</option>
        </select>
        <select value={sortBy} onChange={(e) => setSortBy(e.target.value)} className="text-sm rounded-xl border border-slate-200 px-3 py-2">
          <option value="recent">Sort: Most Recent</option>
          <option value="deadline">Sort: Nearest Deadline</option>
          <option value="amount_desc">Sort: Highest Price</option>
          <option value="amount_asc">Sort: Lowest Price</option>
        </select>
      </div>

      {loading ? (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4 animate-pulse">
          {[1, 2, 3, 4, 5, 6].map((i) => (
            <div key={i} className="h-44 rounded-2xl bg-slate-200/70" />
          ))}
        </div>
      ) : items.length === 0 ? (
        <div className="card-elevated p-8 text-center text-sm text-slate-500">
          No purchases match your filters.
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {items.map((p) => (
            <div key={p.id} className="card-elevated p-5 flex flex-col justify-between space-y-4">
              <div className="space-y-2">
                <div className="flex items-start justify-between gap-2">
                  <div>
                    <span className="text-[11px] font-semibold uppercase tracking-wide text-teal-700">
                      {p.category} {p.is_demo ? "• Demo" : "• User"}
                    </span>
                    <h3 className="font-bold text-base text-slate-900">{p.product_name}</h3>
                    <p className="text-xs text-slate-500">
                      {p.brand} • {p.seller_name}
                    </p>
                  </div>
                  <div className="text-right font-bold text-slate-900">
                    ₹{Number(p.purchase_amount).toLocaleString("en-IN")}
                  </div>
                </div>

                <div className="text-xs text-slate-600 space-y-1">
                  <div>Delivered: {p.delivery_date || "Not recorded"}</div>
                  <div>Invoice: {p.invoice_reference || "—"}</div>
                </div>

                <div className="flex flex-wrap gap-1.5 pt-1">
                  <StatusBadge status={p.windows.replacement.status} lang={lang} />
                  <StatusBadge status={p.windows.warranty.status} lang={lang} />
                </div>
              </div>

              <div className="flex items-center justify-between pt-2 border-t border-slate-100">
                <button
                  onClick={() => openDetail(p.id)}
                  className="inline-flex items-center gap-1.5 text-xs font-semibold text-teal-700 hover:text-teal-900"
                >
                  <Eye className="w-3.5 h-3.5" />
                  Details & Policies
                </button>
                <button
                  onClick={() => handleDelete(p.id, p.product_name)}
                  className="inline-flex items-center gap-1 text-xs text-rose-600 hover:text-rose-800"
                >
                  <Trash2 className="w-3.5 h-3.5" />
                  {t(lang, "delete")}
                </button>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Detail Modal */}
      {selectedDetail && (
        <div className="fixed inset-0 bg-slate-900/50 z-50 flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl max-w-2xl w-full max-h-[85vh] overflow-y-auto p-6 space-y-4 shadow-xl">
            <div className="flex items-start justify-between">
              <div>
                <h2 className="text-xl font-bold text-slate-900">{selectedDetail.product_name}</h2>
                <p className="text-sm text-slate-500">
                  {selectedDetail.seller_name} • Invoice {selectedDetail.invoice_reference || "N/A"}
                </p>
              </div>
              <button onClick={() => setSelectedDetail(null)} className="p-1.5 rounded-lg hover:bg-slate-100">
                <X className="w-5 h-5" />
              </button>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 text-xs">
              {(["return", "replacement", "warranty"] as const).map((k) => {
                const w = selectedDetail.windows[k];
                return (
                  <div key={k} className="p-3 rounded-xl border border-slate-200 bg-slate-50 space-y-1">
                    <div className="font-bold uppercase text-slate-600">{k}</div>
                    <StatusBadge status={w.status} lang={lang} />
                    <div>Deadline: {w.deadline_date || "Missing"}</div>
                  </div>
                );
              })}
            </div>

            <div className="space-y-2">
              <h3 className="font-bold text-sm text-slate-900">Associated Policy Clauses</h3>
              <div className="space-y-2 max-h-60 overflow-y-auto">
                {(selectedDetail.associated_policies || []).map((pol: any) => (
                  <div key={pol.clause_code} className="p-3 rounded-xl border border-slate-200 text-xs space-y-1">
                    <div className="font-semibold text-slate-900">
                      {pol.clause_code}: {pol.section_title}
                    </div>
                    <p className="text-slate-600">{pol.content}</p>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
