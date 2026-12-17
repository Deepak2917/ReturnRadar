import React, { useState } from "react";
import { NavLink, useNavigate } from "react-router-dom";
import {
  BarChart3,
  Bell,
  BookOpen,
  GitCompare,
  LayoutDashboard,
  MessageSquareText,
  PlusCircle,
  RotateCcw,
  Search,
  Shield,
  ShoppingBag,
} from "lucide-react";
import { usePreferences } from "../hooks/usePreferences";
import { t } from "../locales/translations";
import { api } from "../services/api";
import { PreferenceLanguage } from "../types";

export function AppLayout({ children }: { children: React.ReactNode }) {
  const { prefLang, lang, setLang, prefs, updatePrefs, health, refreshHealth } = usePreferences();
  const [quickQuery, setQuickQuery] = useState("");
  const [resetting, setResetting] = useState(false);
  const navigate = useNavigate();

  const navItems = [
    { to: "/", label: t(lang, "nav_dashboard"), icon: LayoutDashboard },
    { to: "/ask", label: t(lang, "nav_ask"), icon: MessageSquareText },
    { to: "/purchases", label: t(lang, "nav_purchases"), icon: ShoppingBag },
    { to: "/add", label: t(lang, "nav_add"), icon: PlusCircle },
    { to: "/policies", label: t(lang, "nav_policies"), icon: BookOpen },
    { to: "/compare", label: t(lang, "nav_compare"), icon: GitCompare },
    { to: "/warranties", label: t(lang, "nav_warranties"), icon: Shield },
    { to: "/reminders", label: t(lang, "nav_reminders"), icon: Bell },
    { to: "/evaluation", label: t(lang, "nav_evaluation"), icon: BarChart3 },
  ];

  const handleQuickSearch = (e: React.FormEvent) => {
    e.preventDefault();
    if (!quickQuery.trim()) return;
    navigate(`/ask?q=${encodeURIComponent(quickQuery.trim())}`);
    setQuickQuery("");
  };

  const handleResetDemo = async () => {
    if (!window.confirm("Restore synthetic demonstration records? Your own added purchases will be preserved.")) {
      return;
    }
    setResetting(true);
    try {
      await api.resetDemo();
      await refreshHealth();
      window.location.reload();
    } finally {
      setResetting(false);
    }
  };

  const paramReady = health?.param2?.status === "ready";

  return (
    <div className="min-h-screen flex flex-col md:flex-row bg-[#FAF9F6] text-[#0F172A]">
      {/* Desktop Left Sidebar */}
      <aside className="hidden md:flex md:w-64 md:flex-col md:fixed md:inset-y-0 bg-white border-r border-slate-200 z-30">
        <div className="px-5 py-5 border-b border-slate-100">
          <div className="flex items-center gap-2.5">
            <div className="w-9 h-9 rounded-xl bg-teal-600 text-white flex items-center justify-center font-bold shadow-sm">
              R
            </div>
            <div>
              <div className="font-bold text-base tracking-tight text-slate-900">{t(lang, "appName")}</div>
              <div className="text-[11px] text-slate-500 leading-tight">{t(lang, "tagline")}</div>
            </div>
          </div>
        </div>

        <nav className="flex-1 px-3 py-4 space-y-1 overflow-y-auto">
          {navItems.map((item) => {
            const Icon = item.icon;
            return (
              <NavLink
                key={item.to}
                to={item.to}
                end={item.to === "/"}
                className={({ isActive }) =>
                  `flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm font-medium transition-colors ${
                    isActive
                      ? "bg-teal-50 text-teal-800 border border-teal-200/70"
                      : "text-slate-600 hover:bg-slate-50 hover:text-slate-900"
                  }`
                }
              >
                <Icon className="w-4 h-4 shrink-0" />
                <span>{item.label}</span>
              </NavLink>
            );
          })}
        </nav>

        <div className="p-4 border-t border-slate-100 space-y-3 bg-slate-50/60">
          <div className="flex items-center justify-between text-xs">
            <span className="text-slate-600">{t(lang, "showDemoData")}</span>
            <input
              type="checkbox"
              checked={prefs.show_demo_data}
              onChange={(e) => updatePrefs({ show_demo_data: e.target.checked }).then(() => window.location.reload())}
              className="accent-teal-600 h-4 w-4 cursor-pointer"
            />
          </div>
          <div className="flex items-center justify-between text-xs">
            <span className="text-slate-600">{t(lang, "demoDateToggle")}</span>
            <input
              type="checkbox"
              checked={prefs.use_demo_reference_date}
              onChange={(e) =>
                updatePrefs({ use_demo_reference_date: e.target.checked }).then(() => window.location.reload())
              }
              className="accent-teal-600 h-4 w-4 cursor-pointer"
            />
          </div>
          <button
            onClick={handleResetDemo}
            disabled={resetting}
            className="w-full flex items-center justify-center gap-1.5 text-xs font-medium px-3 py-2 rounded-lg border border-slate-200 bg-white hover:bg-slate-100 text-slate-700"
          >
            <RotateCcw className="w-3.5 h-3.5" />
            {resetting ? "..." : t(lang, "resetDemo")}
          </button>
        </div>
      </aside>

      {/* Main Content Shell */}
      <div className="flex-1 md:pl-64 flex flex-col min-h-screen pb-20 md:pb-0">
        {/* Top Bar */}
        <header className="sticky top-0 z-20 bg-white/95 backdrop-blur border-b border-slate-200 px-4 md:px-6 py-3">
          <div className="max-w-7xl mx-auto flex flex-wrap items-center justify-between gap-3">
            <form onSubmit={handleQuickSearch} className="flex-1 min-w-[220px] max-w-xl relative">
              <Search className="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
              <input
                type="text"
                value={quickQuery}
                onChange={(e) => setQuickQuery(e.target.value)}
                placeholder={t(lang, "askPlaceholder")}
                className="w-full pl-9 pr-4 py-2 text-sm rounded-xl border border-slate-200 bg-slate-50 focus:bg-white focus:outline-none focus:ring-2 focus:ring-teal-500/30 focus:border-teal-600"
              />
            </form>

            <div className="flex items-center gap-2.5">
              <span
                className={`hidden sm:inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-medium border ${
                  paramReady
                    ? "bg-emerald-50 text-emerald-800 border-emerald-200"
                    : "bg-amber-50 text-amber-800 border-amber-200"
                }`}
              >
                <span className={`w-2 h-2 rounded-full ${paramReady ? "bg-emerald-500" : "bg-amber-500"}`} />
                {paramReady ? "Param 2 Live Ready" : "Param 2 Pending API Spec"}
              </span>

              <select
                aria-label="Language Selector"
                value={prefLang}
                onChange={(e) => setLang(e.target.value as PreferenceLanguage)}
                className="text-sm font-medium rounded-xl border border-slate-200 bg-white px-3 py-1.5 text-slate-800 focus:outline-none focus:ring-2 focus:ring-teal-500/30"
              >
                <option value="auto">Auto-detect (Query Language)</option>
                <option value="en">English</option>
                <option value="te">తెలుగు (Telugu)</option>
                <option value="hi">हिन्दी (Hindi)</option>
              </select>
            </div>
          </div>

          <div className="max-w-7xl mx-auto mt-2 text-[11px] text-slate-500 flex items-center justify-between">
            <span>{t(lang, "demoBanner")}</span>
          </div>
        </header>

        <main className="flex-1 max-w-7xl w-full mx-auto px-4 md:px-6 py-6">{children}</main>
      </div>

      {/* Mobile Bottom Navigation */}
      <nav className="md:hidden fixed bottom-0 inset-x-0 bg-white border-t border-slate-200 z-30 flex items-center justify-start gap-1 px-2 py-1.5 overflow-x-auto">
        {navItems.map((item) => {
          const Icon = item.icon;
          return (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.to === "/"}
              className={({ isActive }) =>
                `flex flex-col items-center justify-center px-2 py-1 rounded-lg text-[10px] font-medium min-w-[56px] ${
                  isActive ? "text-teal-700 bg-teal-50" : "text-slate-600"
                }`
              }
            >
              <Icon className="w-4 h-4 mb-0.5" />
              <span className="truncate max-w-[60px]">{item.label}</span>
            </NavLink>
          );
        })}
      </nav>
    </div>
  );
}
