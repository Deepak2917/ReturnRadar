import React, { useState } from "react";
import { useNavigate } from "react-router-dom";
import { FileUp, FileText, PenLine, CheckCircle2 } from "lucide-react";
import { usePreferences } from "../hooks/usePreferences";
import { t } from "../locales/translations";
import { api } from "../services/api";

export function AddPurchasePage() {
  const { lang } = usePreferences();
  const navigate = useNavigate();
  const [tab, setTab] = useState<"pdf" | "text" | "manual">("manual");
  const [receiptText, setReceiptText] = useState("");
  const [previewNotice, setPreviewNotice] = useState<string | null>(null);
  const [invoiceFilename, setInvoiceFilename] = useState<string | null>(null);
  const [redactedExcerpt, setRedactedExcerpt] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const [form, setForm] = useState({
    product_name: "",
    brand: "",
    category: "Electronics",
    model_number: "",
    seller_name: "BazaarCart",
    purchase_amount: "",
    purchase_date: new Date().toISOString().slice(0, 10),
    delivery_date: new Date().toISOString().slice(0, 10),
    invoice_reference: "",
    order_reference: "",
    return_duration_days: "7",
    replacement_duration_days: "7",
    warranty_duration_months: "12",
    notes: "",
  });

  const applyExtracted = (res: any) => {
    setPreviewNotice(res.message);
    setInvoiceFilename(res.filename || null);
    const ex = res.extracted || {};
    setRedactedExcerpt(ex.redacted_excerpt || null);
    setForm((prev) => ({
      ...prev,
      product_name: ex.product_name || prev.product_name,
      seller_name: ex.seller_name || prev.seller_name,
      purchase_amount: ex.purchase_amount ? String(ex.purchase_amount) : prev.purchase_amount,
      purchase_date: ex.purchase_date || prev.purchase_date,
      invoice_reference: ex.invoice_reference || prev.invoice_reference,
      order_reference: ex.order_reference || prev.order_reference,
    }));
  };

  const handleFileChange = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setError(null);
    try {
      const res = await api.previewInvoiceFile(file);
      applyExtracted(res);
    } catch (err: any) {
      setError(err.message || "Invoice upload failed");
    }
  };

  const handleParseText = async () => {
    setError(null);
    try {
      const res = await api.previewInvoiceText(receiptText);
      applyExtracted(res);
    } catch (err: any) {
      setError(err.message || "Receipt parsing failed");
    }
  };

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    setError(null);
    try {
      await api.createPurchase({
        product_name: form.product_name,
        brand: form.brand || "Generic",
        category: form.category,
        model_number: form.model_number || null,
        seller_name: form.seller_name,
        purchase_amount: Number(form.purchase_amount),
        purchase_date: form.purchase_date || null,
        delivery_date: form.delivery_date || null,
        invoice_reference: form.invoice_reference || null,
        order_reference: form.order_reference || null,
        return_duration_days: form.return_duration_days === "" ? null : Number(form.return_duration_days),
        replacement_duration_days: form.replacement_duration_days === "" ? null : Number(form.replacement_duration_days),
        warranty_duration_months: form.warranty_duration_months === "" ? null : Number(form.warranty_duration_months),
        notes: form.notes || null,
        invoice_filename: invoiceFilename,
        invoice_excerpt_redacted: redactedExcerpt,
      });
      navigate("/purchases");
    } catch (err: any) {
      setError(err.message || "Failed to save purchase");
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="max-w-3xl mx-auto space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">{t(lang, "nav_add")}</h1>
        <p className="text-sm text-slate-500">
          Upload a digital PDF/text invoice, paste a receipt, or enter details manually. Editable preview is required before saving.
        </p>
      </div>

      {/* Mode Tabs */}
      <div className="flex gap-2">
        {[
          { id: "manual", label: "Manual Entry", icon: PenLine },
          { id: "pdf", label: "Digital PDF Invoice", icon: FileUp },
          { id: "text", label: "Paste Receipt Text", icon: FileText },
        ].map((item) => {
          const Icon = item.icon;
          return (
            <button
              key={item.id}
              type="button"
              onClick={() => setTab(item.id as any)}
              className={`inline-flex items-center gap-2 px-4 py-2 rounded-xl text-sm font-semibold border ${
                tab === item.id
                  ? "bg-teal-600 text-white border-teal-600"
                  : "bg-white text-slate-700 border-slate-200 hover:bg-slate-50"
              }`}
            >
              <Icon className="w-4 h-4" />
              {item.label}
            </button>
          );
        })}
      </div>

      {tab === "pdf" && (
        <div className="card-elevated p-5 space-y-3">
          <label className="block text-sm font-semibold text-slate-800">
            Select digital PDF or TXT invoice (max 5 MB, no OCR AI used)
          </label>
          <input type="file" accept=".pdf,.txt" onChange={handleFileChange} className="text-sm" />
        </div>
      )}

      {tab === "text" && (
        <div className="card-elevated p-5 space-y-3">
          <textarea
            rows={5}
            value={receiptText}
            onChange={(e) => setReceiptText(e.target.value)}
            placeholder={"Seller: BazaarCart\nProduct: EchoBuds S\nInvoice No: INV-2026-991\nDate: 2026-12-16\nGrand Total: INR 3499"}
            className="w-full rounded-xl border border-slate-200 p-3 text-sm"
          />
          <button
            type="button"
            onClick={handleParseText}
            className="px-4 py-2 rounded-xl bg-slate-900 text-white text-sm font-semibold"
          >
            Extract Fields to Editable Preview
          </button>
        </div>
      )}

      {previewNotice && (
        <div className="rounded-xl border border-teal-200 bg-teal-50 p-3 text-sm text-teal-900 flex items-center gap-2">
          <CheckCircle2 className="w-4 h-4 shrink-0" />
          <span>{previewNotice}</span>
        </div>
      )}

      {error && <div className="rounded-xl border border-rose-200 bg-rose-50 p-3 text-sm text-rose-800">{error}</div>}

      {/* Editable Confirmation Form */}
      <form onSubmit={handleSave} className="card-elevated p-6 space-y-4">
        <h2 className="font-bold text-base text-slate-900">Confirm Purchase Details</h2>
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div>
            <label className="block text-xs font-semibold text-slate-600 mb-1">Product Name *</label>
            <input required value={form.product_name} onChange={(e) => setForm({ ...form, product_name: e.target.value })} className="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm" />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-600 mb-1">Brand *</label>
            <input required value={form.brand} onChange={(e) => setForm({ ...form, brand: e.target.value })} className="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm" />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-600 mb-1">Category *</label>
            <select value={form.category} onChange={(e) => setForm({ ...form, category: e.target.value })} className="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm">
              <option value="Electronics">Electronics</option>
              <option value="Footwear">Footwear</option>
              <option value="Clothing">Clothing</option>
              <option value="Home appliances">Home appliances</option>
              <option value="Furniture">Furniture</option>
              <option value="Accessories">Accessories</option>
            </select>
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-600 mb-1">Seller Name *</label>
            <input required value={form.seller_name} onChange={(e) => setForm({ ...form, seller_name: e.target.value })} className="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm" />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-600 mb-1">Purchase Amount (INR) *</label>
            <input required type="number" min="1" step="0.01" value={form.purchase_amount} onChange={(e) => setForm({ ...form, purchase_amount: e.target.value })} className="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm" />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-600 mb-1">Invoice Number</label>
            <input value={form.invoice_reference} onChange={(e) => setForm({ ...form, invoice_reference: e.target.value })} className="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm" />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-600 mb-1">Purchase Date</label>
            <input type="date" value={form.purchase_date} onChange={(e) => setForm({ ...form, purchase_date: e.target.value })} className="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm" />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-600 mb-1">Delivery Date</label>
            <input type="date" value={form.delivery_date} onChange={(e) => setForm({ ...form, delivery_date: e.target.value })} className="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm" />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-600 mb-1">Return Days (blank = unknown)</label>
            <input type="number" min="0" value={form.return_duration_days} onChange={(e) => setForm({ ...form, return_duration_days: e.target.value })} className="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm" />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-600 mb-1">Replacement Days (blank = unknown)</label>
            <input type="number" min="0" value={form.replacement_duration_days} onChange={(e) => setForm({ ...form, replacement_duration_days: e.target.value })} className="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm" />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-600 mb-1">Warranty Months</label>
            <input type="number" min="0" value={form.warranty_duration_months} onChange={(e) => setForm({ ...form, warranty_duration_months: e.target.value })} className="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm" />
          </div>
        </div>

        <button
          type="submit"
          disabled={saving}
          className="px-6 py-2.5 rounded-xl bg-teal-600 hover:bg-teal-700 text-white font-semibold text-sm"
        >
          {saving ? t(lang, "loading") : "Confirm & Save Purchase"}
        </button>
      </form>
    </div>
  );
}
