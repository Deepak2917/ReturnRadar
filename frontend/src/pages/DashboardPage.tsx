import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { AlertTriangle, ArrowRight, CalendarClock, IndianRupee, PackageCheck, ShieldCheck } from "lucide-react";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { StatusBadge } from "../components/StatusBadge";
import { usePreferences } from "../hooks/usePreferences";
import { t } from "../locales/translations";
import { api } from "../services/api";

export function DashboardPage() {
  const { lang } = usePreferences();
  const [data, setData] = useState<any>(null);
  const [category, setCategory] = useState("");
  const [seller, setSeller] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await api.getDashboard({ category: category || undefined, seller: seller || undefined });
      setData(res);
    } catch (err: any) {
      setError(err.message || "Failed to load dashboard");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, [category, seller]);

  if (loading) {
    return (
      <div className="space-y-4 animate-pulse">
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          {[1, 2, 3, 4].map((i) => (
            <div key={i} className="h-28 rounded-2xl bg-slate-200/70" />
          ))}
        </div>
        <div className="h-72 rounded-2xl bg-slate-200/70" />
      </div>
    );
  }

  if (error || !data) {
    return (
      <div className="card-elevated p-6 text-center space-y-3">
        <p className="text-rose-700 font-medium">{error || "Unable to load dashboard"}</p>
        <button onClick={load} className="px-4 py-2 rounded-xl bg-teal-600 text-white text-sm font-medium">
          {t(lang, "retry")}
        </button>
      </div>
    );
  }

  const statCards = [
    { label: t(lang, "totalPurchases"), value: data.total_purchases, icon: PackageCheck, accent: "text-teal-700 bg-teal-50" },
    {
      label: t(lang, "totalValue"),
      value: `₹${Number(data.total_recorded_value).toLocaleString("en-IN")}`,
      icon: IndianRupee,
      accent: "text-slate-800 bg-slate-100",
    },
    {
      label: `${t(lang, "activeReturns")} / ${t(lang, "activeReplacements")}`,
      value: `${data.active_return_windows} / ${data.active_replacement_windows}`,
      icon: CalendarClock,
      accent: "text-emerald-700 bg-emerald-50",
    },
    {
      label: t(lang, "activeWarranties"),
      value: data.active_warranties,
      icon: ShieldCheck,
      accent: "text-teal-700 bg-teal-50",
    },
  ];

  return (
    <div className="space-y-6">
      {/* Header & Filters */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">{t(lang, "nav_dashboard")}</h1>
          <p className="text-sm text-slate-500">Reference calculation date: {data.reference_date}</p>
        </div>
        <div className="flex flex-wrap gap-2">
          <select
            value={category}
            onChange={(e) => setCategory(e.target.value)}
            className="text-sm rounded-xl border border-slate-200 bg-white px-3 py-2"
          >
            <option value="">All Categories</option>
            {(data.available_categories || []).map((c: string) => (
              <option key={c} value={c}>
                {c}
              </option>
            ))}
          </select>
          <select
            value={seller}
            onChange={(e) => setSeller(e.target.value)}
            className="text-sm rounded-xl border border-slate-200 bg-white px-3 py-2"
          >
            <option value="">All Sellers</option>
            {(data.available_sellers || []).map((s: string) => (
              <option key={s} value={s}>
                {s}
              </option>
            ))}
          </select>
        </div>
      </div>

      {/* KPI Grid */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        {statCards.map((card) => {
          const Icon = card.icon;
          return (
            <div key={card.label} className="card-elevated p-5 flex items-start justify-between">
              <div>
                <div className="text-xs font-medium text-slate-500">{card.label}</div>
                <div className="text-2xl font-bold text-slate-900 mt-1">{card.value}</div>
              </div>
              <div className={`p-2.5 rounded-xl ${card.accent}`}>
                <Icon className="w-5 h-5" />
              </div>
            </div>
          );
        })}
      </div>

      {/* Approaching Deadline Highlight Banner */}
      <div className="card-elevated p-5 border-amber-200/90 bg-amber-50/40 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div className="flex items-start gap-3">
          <AlertTriangle className="w-5 h-5 text-amber-600 shrink-0 mt-0.5" />
          <div>
            <div className="font-semibold text-slate-900">
              {t(lang, "expiringWindows")}: {data.expiring_protection_windows} purchases
            </div>
            <div className="text-sm text-slate-600">
              {t(lang, "approachingValue")}:{" "}
              <span className="font-semibold text-slate-900">
                ₹{Number(data.approaching_deadline_value).toLocaleString("en-IN")}
              </span>
            </div>
          </div>
        </div>
        <Link
          to="/ask"
          className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-teal-600 text-white text-sm font-semibold hover:bg-teal-700 shrink-0"
        >
          {t(lang, "nav_ask")}
          <ArrowRight className="w-4 h-4" />
        </Link>
      </div>

      {/* Deadlines + Category Chart */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 card-elevated p-5 space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="font-bold text-base text-slate-900">{t(lang, "upcomingDeadlines")}</h2>
            <Link to="/reminders" className="text-xs font-semibold text-teal-700 hover:underline">
              {t(lang, "nav_reminders")} →
            </Link>
          </div>
          {data.upcoming_deadlines.length === 0 ? (
            <p className="text-sm text-slate-500 py-6 text-center">No approaching deadlines for current filter.</p>
          ) : (
            <div className="divide-y divide-slate-100">
              {data.upcoming_deadlines.map((d: any, idx: number) => (
                <div key={`${d.purchase_id}-${d.window_type}-${idx}`} className="py-3 flex items-center justify-between gap-3">
                  <div>
                    <div className="font-semibold text-sm text-slate-900">{d.product_name}</div>
                    <div className="text-xs text-slate-500">
                      {d.seller_name} • {d.window_type.toUpperCase()} • Due {d.deadline_date} (₹{Number(d.purchase_amount).toLocaleString("en-IN")})
                    </div>
                  </div>
                  <div className="flex items-center gap-2 shrink-0">
                    <span className="text-xs font-semibold text-slate-700">
                      {d.days_remaining === 0 ? "Today" : `${d.days_remaining}d left`}
                    </span>
                    <StatusBadge status={d.status} lang={lang} />
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        <div className="card-elevated p-5 space-y-4">
          <h2 className="font-bold text-base text-slate-900">Value by Category (INR)</h2>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data.category_breakdown || []} layout="vertical" margin={{ left: 10, right: 16 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis
                  type="number"
                  tick={{ fontSize: 11 }}
                  tickFormatter={(v: number) => (v >= 1000 ? `₹${Math.round(v / 1000)}k` : `₹${v}`)}
                />
                <YAxis type="category" dataKey="category" width={95} tick={{ fontSize: 11 }} />
                <Tooltip formatter={(v: any) => `₹${Number(v).toLocaleString("en-IN")}`} />
                <Bar dataKey="value" fill="#0D9488" radius={[0, 6, 6, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Recent Purchases */}
      <div className="card-elevated p-5 space-y-4">
        <div className="flex items-center justify-between">
          <h2 className="font-bold text-base text-slate-900">{t(lang, "recentPurchases")}</h2>
          <Link to="/purchases" className="text-xs font-semibold text-teal-700 hover:underline">
            {t(lang, "nav_purchases")} →
          </Link>
        </div>
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {(data.recent_purchases || []).map((p: any) => (
            <div key={p.id} className="rounded-xl border border-slate-200 p-4 space-y-2 bg-slate-50/40">
              <div className="flex items-start justify-between gap-2">
                <div>
                  <div className="font-semibold text-sm text-slate-900">{p.product_name}</div>
                  <div className="text-xs text-slate-500">
                    {p.seller_name} • {p.category}
                  </div>
                </div>
                <span className="font-bold text-sm text-slate-900">₹{Number(p.purchase_amount).toLocaleString("en-IN")}</span>
              </div>
              <div className="flex flex-wrap gap-1.5 pt-1">
                <StatusBadge status={p.windows.replacement.status} lang={lang} />
                <StatusBadge status={p.windows.warranty.status} lang={lang} />
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
