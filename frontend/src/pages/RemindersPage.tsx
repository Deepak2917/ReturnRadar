import React, { useEffect, useState } from "react";
import { Bell, CheckCircle2, Download, Plus, Trash2 } from "lucide-react";
import { usePreferences } from "../hooks/usePreferences";
import { t } from "../locales/translations";
import { api } from "../services/api";

export function RemindersPage() {
  const { lang } = usePreferences();
  const [items, setItems] = useState<any[]>([]);
  const [title, setTitle] = useState("");
  const [dueDate, setDueDate] = useState("2026-12-20");
  const [type, setType] = useState("custom");
  const [notes, setNotes] = useState("");
  const [loading, setLoading] = useState(true);

  const load = async () => {
    setLoading(true);
    try {
      const res = await api.getReminders();
      setItems(res.items || []);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!title.trim()) return;
    await api.createReminder({ title: title.trim(), reminder_type: type, due_date: dueDate, notes });
    setTitle("");
    setNotes("");
    load();
  };

  const toggleDone = async (id: number, current: boolean) => {
    await api.updateReminder(id, { is_completed: !current });
    load();
  };

  const remove = async (id: number) => {
    await api.deleteReminder(id);
    load();
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">{t(lang, "nav_reminders")}</h1>
        <p className="text-sm text-slate-500">
          Track return, replacement, warranty, and custom reminders. Export any reminder directly as an `.ics` calendar event.
        </p>
      </div>

      <form onSubmit={handleCreate} className="card-elevated p-5 grid grid-cols-1 sm:grid-cols-4 gap-3 items-end">
        <div className="sm:col-span-2">
          <label className="block text-xs font-semibold text-slate-600 mb-1">Reminder Title</label>
          <input
            required
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            placeholder="e.g. Submit EchoBuds S claim before 18 Dec"
            className="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm"
          />
        </div>
        <div>
          <label className="block text-xs font-semibold text-slate-600 mb-1">Due Date</label>
          <input
            required
            type="date"
            value={dueDate}
            onChange={(e) => setDueDate(e.target.value)}
            className="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm"
          />
        </div>
        <div className="flex gap-2">
          <select value={type} onChange={(e) => setType(e.target.value)} className="rounded-xl border border-slate-200 px-2.5 py-2 text-sm flex-1">
            <option value="custom">Custom</option>
            <option value="return">Return</option>
            <option value="replacement">Replacement</option>
            <option value="warranty">Warranty</option>
          </select>
          <button type="submit" className="px-4 py-2 rounded-xl bg-teal-600 text-white text-sm font-semibold">
            <Plus className="w-4 h-4 inline" />
          </button>
        </div>
      </form>

      {loading ? (
        <div className="h-48 rounded-2xl bg-slate-200/70 animate-pulse" />
      ) : (
        <div className="space-y-3">
          {items.map((r) => (
            <div
              key={r.id}
              className={`card-elevated p-4 flex flex-col sm:flex-row sm:items-center justify-between gap-3 ${
                r.is_completed ? "opacity-60" : ""
              }`}
            >
              <div className="flex items-start gap-3">
                <button
                  onClick={() => toggleDone(r.id, r.is_completed)}
                  className={`mt-0.5 p-1 rounded-full border ${
                    r.is_completed ? "bg-emerald-600 text-white border-emerald-600" : "border-slate-300 text-transparent"
                  }`}
                  aria-label="Toggle completed"
                >
                  <CheckCircle2 className="w-4 h-4" />
                </button>
                <div>
                  <div className={`font-semibold text-sm ${r.is_completed ? "line-through text-slate-500" : "text-slate-900"}`}>
                    {r.title}
                  </div>
                  <div className="text-xs text-slate-500">
                    <Bell className="w-3 h-3 inline mr-1" />
                    {r.reminder_type.toUpperCase()} • Due {r.due_date}
                    {r.notes ? ` • ${r.notes}` : ""}
                  </div>
                </div>
              </div>

              <div className="flex items-center gap-2 shrink-0">
                <a
                  href={`/api/reminders/${r.id}/ics`}
                  download
                  className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg border border-slate-200 text-xs font-semibold text-slate-700 hover:bg-slate-50"
                >
                  <Download className="w-3.5 h-3.5" />
                  Export .ICS
                </a>
                <button
                  onClick={() => remove(r.id)}
                  className="p-1.5 rounded-lg text-rose-600 hover:bg-rose-50"
                  aria-label="Delete reminder"
                >
                  <Trash2 className="w-4 h-4" />
                </button>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
