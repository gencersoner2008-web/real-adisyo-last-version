import { useEffect, useMemo, useState } from "react";
import { ExternalLink, ImagePlus, MonitorPlay, Save, Trash2 } from "lucide-react";
import { toast } from "sonner";
import { api, categoryLabel, formatTL, sizeLabel } from "@/lib/api";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Checkbox } from "@/components/ui/checkbox";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";

const emptyScreen = () => ({ product_ids: [], media_urls: [], rotation_seconds: 12, rotation_degrees: 0 });

const screenName = (key) => (key === "screen1" ? "Ekran 1" : "Ekran 2");

export default function DisplaySettingsPage() {
  const [products, setProducts] = useState([]);
  const [screens, setScreens] = useState({ screen1: emptyScreen(), screen2: emptyScreen() });
  const [mediaDraft, setMediaDraft] = useState({ screen1: "", screen2: "" });
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);

  const load = async () => {
    try {
      const [{ data: productData }, { data: config }] = await Promise.all([
        api.get("/products"),
        api.get("/displays/config"),
      ]);
      setProducts(productData || []);
      setScreens({
        screen1: { ...emptyScreen(), ...(config?.screen1 || {}) },
        screen2: { ...emptyScreen(), ...(config?.screen2 || {}) },
      });
    } catch (err) {
      toast.error(err?.response?.data?.detail || "Ekran ayarları yüklenemedi");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { load(); }, []);

  const groupedProducts = useMemo(() => ({
    hot: products.filter((p) => p.category === "hot"),
    cold: products.filter((p) => p.category === "cold"),
    other: products.filter((p) => p.category === "other"),
  }), [products]);

  const toggleProduct = (screenKey, productId) => {
    setScreens((current) => {
      const selected = current[screenKey].product_ids || [];
      const next = selected.includes(productId)
        ? selected.filter((id) => id !== productId)
        : [...selected, productId];
      return { ...current, [screenKey]: { ...current[screenKey], product_ids: next } };
    });
  };

  const addMedia = (screenKey) => {
    const url = mediaDraft[screenKey].trim();
    if (!url) return;
    setScreens((current) => ({
      ...current,
      [screenKey]: { ...current[screenKey], media_urls: [...(current[screenKey].media_urls || []), url] },
    }));
    setMediaDraft((current) => ({ ...current, [screenKey]: "" }));
  };

  const addSampleMedia = (screenKey) => {
    setScreens((current) => {
      const existing = current[screenKey].media_urls || [];
      const samples = ["/real-coffee-menu.jpg", "/real-coffee-cup.png", "/real-coffee-loop.gif"].filter((url) => !existing.includes(url));
      return { ...current, [screenKey]: { ...current[screenKey], media_urls: [...existing, ...samples] } };
    });
  };

  const removeMedia = (screenKey, index) => {
    setScreens((current) => ({
      ...current,
      [screenKey]: { ...current[screenKey], media_urls: current[screenKey].media_urls.filter((_, i) => i !== index) },
    }));
  };

  const save = async () => {
    setSaving(true);
    try {
      await api.put("/displays/config", screens);
      toast.success("Ekran ayarları kaydedildi");
    } catch (err) {
      toast.error(err?.response?.data?.detail || "Ekran ayarları kaydedilemedi");
    } finally {
      setSaving(false);
    }
  };

  const displayUrl = (screenKey) => `${window.location.origin}/ekran/${screenKey.replace("screen", "screen-")}`;

  if (loading) return <div className="py-16 text-center text-[#6B5D54]">Ekran ayarları yükleniyor...</div>;

  return (
    <div className="space-y-8">
      <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-4">
        <div>
          <p className="text-xs uppercase tracking-[0.24em] text-[#C8664D]">Müşteri ekranları</p>
          <h1 className="font-display text-3xl sm:text-4xl font-bold mt-1">Fiyat Ekranları</h1>
          <p className="text-[#6B5D54] mt-2">İki TV için farklı ürün listeleri ve reklam slaytları hazırlayın.</p>
        </div>
        <Button onClick={save} disabled={saving} className="bg-[#C8664D] hover:bg-[#B45640] text-white rounded-full px-6">
          <Save className="w-4 h-4 mr-2" /> {saving ? "Kaydediliyor..." : "Ayarları Kaydet"}
        </Button>
      </div>

      <div className="grid xl:grid-cols-2 gap-6">
        {(["screen1", "screen2"]).map((screenKey) => (
          <section key={screenKey} className="rounded-2xl border border-[#E6DDD1] bg-white p-5 space-y-5 shadow-sm">
            <div className="flex items-center justify-between gap-3">
              <div>
                <h2 className="font-display text-2xl font-bold text-[#2C1F16]">{screenName(screenKey)}</h2>
                <p className="text-xs text-[#6B5D54] mt-1">{screens[screenKey].product_ids.length} ürün seçildi</p>
              </div>
              <a href={displayUrl(screenKey)} target="_blank" rel="noreferrer" className="inline-flex items-center text-sm text-[#C8664D] hover:underline">
                <ExternalLink className="w-4 h-4 mr-1" /> TV ekranını aç
              </a>
            </div>

            <div className="space-y-3">
              {Object.entries(groupedProducts).map(([category, categoryProducts]) => (
                <div key={category} className="rounded-xl border border-[#F0E8DD] overflow-hidden">
                  <div className="px-3 py-2 bg-[#F9F6F0] text-xs font-bold uppercase tracking-wider text-[#6B5D54]">{categoryLabel(category)}</div>
                  <div className="max-h-52 overflow-y-auto divide-y divide-[#F2EBE1]">
                    {categoryProducts.map((product) => {
                      const checked = screens[screenKey].product_ids.includes(product.id);
                      const prices = product.category === "hot"
                        ? ["tall", "grande", "venti"].filter((s) => !Array.isArray(product.available_sizes) || product.available_sizes.includes(s)).map((s) => `${sizeLabel(s)} ${formatTL(product[`price_${s}`])}`).join(" • ")
                        : formatTL(product.price);
                      return (
                        <label key={product.id} className={`flex items-center gap-3 px-3 py-2.5 cursor-pointer ${checked ? "bg-[#FFF4EE]" : "hover:bg-[#FFFBF7]"}`}>
                          <Checkbox checked={checked} onCheckedChange={() => toggleProduct(screenKey, product.id)} />
                          <span className="min-w-0 flex-1">
                            <span className="block text-sm font-medium text-[#2C1F16] truncate">{product.name}</span>
                            <span className="block text-xs text-[#C8664D] mt-0.5">{prices}</span>
                          </span>
                        </label>
                      );
                    })}
                  </div>
                </div>
              ))}
            </div>

            <div className="rounded-xl border border-[#E6DDD1] bg-[#F9F6F0] p-4 space-y-3">
              <div className="flex items-center justify-between">
                <div>
                  <Label>Reklam geçiş süresi</Label>
                  <p className="text-[11px] text-[#6B5D54] mt-1">Fiyat listesi sabit kalır, reklam alanı bu aralıkta değişir.</p>
                </div>
                <Select value={String(screens[screenKey].rotation_seconds)} onValueChange={(value) => setScreens((current) => ({ ...current, [screenKey]: { ...current[screenKey], rotation_seconds: Number(value) } }))}>
                  <SelectTrigger className="w-28 bg-white"><SelectValue /></SelectTrigger>
                  <SelectContent>
                    <SelectItem value="8">8 saniye</SelectItem>
                    <SelectItem value="12">12 saniye</SelectItem>
                    <SelectItem value="15">15 saniye</SelectItem>
                    <SelectItem value="20">20 saniye</SelectItem>
                  </SelectContent>
                </Select>
              </div>
              <div className="flex items-center justify-between gap-3">
                <div>
                  <Label>Ekran döndürme</Label>
                  <p className="text-[11px] text-[#6B5D54] mt-1">TV dikey/yatay kullanım için yön.</p>
                </div>
                <Select value={String(screens[screenKey].rotation_degrees)} onValueChange={(value) => setScreens((current) => ({ ...current, [screenKey]: { ...current[screenKey], rotation_degrees: Number(value) } }))}>
                  <SelectTrigger className="w-28 bg-white"><SelectValue /></SelectTrigger>
                  <SelectContent>
                    <SelectItem value="0">0°</SelectItem>
                    <SelectItem value="90">90°</SelectItem>
                    <SelectItem value="180">180°</SelectItem>
                    <SelectItem value="270">270°</SelectItem>
                  </SelectContent>
                </Select>
              </div>
              <div className="flex gap-2">
                <Input value={mediaDraft[screenKey]} onChange={(e) => setMediaDraft((current) => ({ ...current, [screenKey]: e.target.value }))} placeholder="Görsel, GIF veya MP4 video URL'si" className="bg-white" />
                <Button type="button" variant="outline" onClick={() => addMedia(screenKey)} className="shrink-0 border-[#C8664D] text-[#C8664D]"><ImagePlus className="w-4 h-4 mr-1" /> Ekle</Button>
                <Button type="button" variant="ghost" onClick={() => addSampleMedia(screenKey)} className="shrink-0 text-[#6B5D54]">Örnekler</Button>
              </div>
              {screens[screenKey].media_urls.length > 0 ? (
                <div className="space-y-2 max-h-36 overflow-y-auto pr-1">
                  {screens[screenKey].media_urls.map((url, index) => (
                    <div key={`${url}-${index}`} className="flex items-center gap-2 rounded-lg bg-white border border-[#E6DDD1] px-2.5 py-2">
                      <span className="text-xs text-[#6B5D54] truncate flex-1">{url}</span>
                      <Button type="button" variant="ghost" size="sm" onClick={() => removeMedia(screenKey, index)} className="h-7 w-7 p-0 text-[#C8664D]"><Trash2 className="w-3.5 h-3.5" /></Button>
                    </div>
                  ))}
                </div>
              ) : (
                <p className="text-xs text-[#6B5D54]">Reklam URL’si eklenmedi. Ekran fiyat listesini göstermeye devam eder.</p>
              )}
            </div>
          </section>
        ))}
      </div>
    </div>
  );
}
