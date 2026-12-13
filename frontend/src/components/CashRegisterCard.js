import { useCallback, useEffect, useState } from "react";
import { Banknote, CheckCircle2, LockKeyhole, RefreshCw } from "lucide-react";
import { toast } from "sonner";
import { api, formatTL } from "@/lib/api";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";

export default function CashRegisterCard() {
  const [summary, setSummary] = useState(null);
  const [opening, setOpening] = useState("");
  const [actual, setActual] = useState("");
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);

  const load = useCallback(async () => {
    try {
      const { data } = await api.get("/cash-register/current");
      setSummary(data);
      if (data?.actual_cash !== null && data?.actual_cash !== undefined) setActual(String(data.actual_cash));
      if (data?.status === "open") setOpening(String(data.opening_amount || 0));
    } catch (_) {
      toast.error("Kasa bilgileri yüklenemedi");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { load(); }, [load]);

  const openRegister = async () => {
    const amount = Number(opening);
    if (!Number.isFinite(amount) || amount < 0) {
      toast.error("Geçerli bir açılış parası girin");
      return;
    }
    setSaving(true);
    try {
      const { data } = await api.post("/cash-register/open", { opening_amount: amount });
      setSummary(data);
      toast.success("Kasa açılış parası kaydedildi");
    } catch (err) {
      toast.error(err?.response?.data?.detail || "Kasa açılamadı");
    } finally {
      setSaving(false);
    }
  };

  const closeRegister = async () => {
    const amount = Number(actual);
    if (!Number.isFinite(amount) || amount < 0) {
      toast.error("Kasa sayım tutarını girin");
      return;
    }
    setSaving(true);
    try {
      const { data } = await api.post("/cash-register/close", { actual_cash: amount });
      setSummary(data);
      toast.success("Kasa kapatıldı ve fark hesaplandı");
    } catch (err) {
      toast.error(err?.response?.data?.detail || "Kasa kapatılamadı");
    } finally {
      setSaving(false);
    }
  };

  if (loading) return <section className="rounded-2xl border border-[#E6DDD1] bg-white p-6">Kasa bilgileri yükleniyor...</section>;

  const open = summary?.status === "open";
  const difference = summary?.difference;

  return (
    <section data-testid="cash-register-card" className="rounded-2xl border border-[#E6DDD1] bg-white p-6 card-shadow space-y-5">
      <div className="flex items-start justify-between gap-4">
        <div className="flex items-center gap-3">
          <div className="w-11 h-11 rounded-xl bg-[#F2EBE1] text-[#C8664D] flex items-center justify-center"><Banknote className="w-5 h-5" /></div>
          <div>
            <p className="text-xs uppercase tracking-[0.24em] text-[#6B5D54]">Günlük kasa</p>
            <h2 className="font-display text-2xl font-bold text-[#2C1F16]">Açılış ve Hasılat</h2>
          </div>
        </div>
        <Button variant="ghost" size="sm" onClick={load} className="text-[#6B5D54]" title="Yenile"><RefreshCw className="w-4 h-4" /></Button>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
        <div className="rounded-xl bg-[#F9F6F0] p-4"><p className="text-xs text-[#6B5D54]">Açılış parası</p><p className="font-display text-2xl font-bold mt-1">{formatTL(summary?.opening_amount)}</p></div>
        <div className="rounded-xl bg-[#FFF4EE] p-4"><p className="text-xs text-[#6B5D54]">Hasılat</p><p className="font-display text-2xl font-bold mt-1 text-[#C8664D]">{formatTL(summary?.revenue)}</p><p className="text-xs text-[#6B5D54] mt-1">{summary?.paid_order_count || 0} kapanan adisyon</p></div>
        <div className="rounded-xl bg-[#2C1F16] text-white p-4"><p className="text-xs text-white/60">Beklenen kasa</p><p className="font-display text-2xl font-bold mt-1">{formatTL(summary?.expected_cash)}</p><p className="text-xs text-white/60 mt-1">Açılış + hasılat</p></div>
      </div>

      {!open && summary?.status !== "closed" && (
        <div className="rounded-xl border border-dashed border-[#C8664D] bg-[#FFF9F4] p-4 space-y-3">
          <div><p className="font-semibold text-[#2C1F16]">Kasa henüz açılmadı</p><p className="text-xs text-[#6B5D54] mt-1">Günün başında kasaya koyduğunuz parayı girin. Bu tutar hasılata dahil değildir.</p></div>
          <div className="flex gap-3 items-end"><div className="flex-1"><Label htmlFor="cash-opening">Açılış parası (₺)</Label><Input id="cash-opening" data-testid="cash-opening-input" type="number" min="0" value={opening} onChange={(e) => setOpening(e.target.value)} placeholder="0" /></div><Button onClick={openRegister} disabled={saving} className="bg-[#C8664D] hover:bg-[#B45640] text-white">Kasa Aç</Button></div>
        </div>
      )}

      {open && (
        <div className="rounded-xl border border-[#E6DDD1] p-4 space-y-3">
          <div className="flex items-center gap-2"><LockKeyhole className="w-4 h-4 text-[#5F704E]" /><p className="font-semibold text-[#2C1F16]">Kasa açık</p><span className="text-xs text-[#6B5D54]">Açılış: {summary.opened_at ? new Date(summary.opened_at).toLocaleString("tr-TR") : "-"}</span></div>
          <div className="flex gap-3 items-end"><div className="flex-1"><Label htmlFor="cash-actual">Kasa sayımı (₺)</Label><Input id="cash-actual" data-testid="cash-actual-input" type="number" min="0" value={actual} onChange={(e) => setActual(e.target.value)} placeholder={String(summary.expected_cash || 0)} /></div><Button onClick={closeRegister} disabled={saving} variant="outline" className="border-[#C8664D] text-[#C8664D]"><CheckCircle2 className="w-4 h-4 mr-2" /> Kasa Kapat</Button></div>
          <p className="text-xs text-[#6B5D54]">Sayım girince gerçek kasa ile beklenen kasa arasındaki fark gösterilir.</p>
        </div>
      )}

      {summary?.status === "closed" && (
        <div className={`rounded-xl p-4 ${difference === 0 ? "bg-[#F0F6EC] text-[#4C643F]" : "bg-[#FFF4EE] text-[#9A4A36]"}`}>
          <p className="font-semibold">Son kasa kapatıldı</p>
          <div className="flex flex-wrap gap-x-6 gap-y-1 text-sm mt-2"><span>Gerçek: {formatTL(summary.actual_cash)}</span><span>Fark: {formatTL(difference)}</span></div>
          <p className="text-xs mt-2 opacity-80">Yeni gün için açılış parasını girerek kasayı tekrar açabilirsiniz.</p>
          <div className="flex gap-3 items-end mt-3"><div className="flex-1"><Label htmlFor="cash-reopen">Yeni açılış parası (₺)</Label><Input id="cash-reopen" type="number" min="0" value={opening} onChange={(e) => setOpening(e.target.value)} /></div><Button onClick={openRegister} disabled={saving} className="bg-[#C8664D] hover:bg-[#B45640] text-white">Yeni Kasa Aç</Button></div>
        </div>
      )}
    </section>
  );
}
