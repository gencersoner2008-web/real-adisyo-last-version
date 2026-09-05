import { useCallback, useEffect, useRef, useState } from "react";
import { RefreshCw } from "lucide-react";
import { useParams } from "react-router-dom";
import { api, formatTL } from "@/lib/api";

const isVideo = (url) => /\.(mp4|webm|ogg)(\?|$)/i.test(url);

export default function DisplayPage() {
  const { screenId = "screen-1" } = useParams();
  const [data, setData] = useState(null);
  const [slideIndex, setSlideIndex] = useState(0);
  const [error, setError] = useState("");
  const wakeLockRef = useRef(null);

  useEffect(() => {
    let active = true;
    const requestWakeLock = async () => {
      if (!active || !("wakeLock" in navigator) || document.visibilityState !== "visible") return;
      try {
        wakeLockRef.current = await navigator.wakeLock.request("screen");
      } catch (_) {
        // Some TV browsers do not support wake lock; the page remains usable.
      }
    };
    requestWakeLock();
    const handleVisibility = () => {
      if (document.visibilityState === "visible") requestWakeLock();
    };
    document.addEventListener("visibilitychange", handleVisibility);
    return () => {
      active = false;
      document.removeEventListener("visibilitychange", handleVisibility);
      wakeLockRef.current?.release?.().catch(() => {});
      wakeLockRef.current = null;
    };
  }, []);

  const load = useCallback(async () => {
    try {
      const { data: payload } = await api.get(`/public/displays/${screenId}`);
      setData(payload);
      setError("");
    } catch (_) {
      setError("Fiyat ekranı yüklenemedi");
    }
  }, [screenId]);

  useEffect(() => {
    load();
    const refresh = window.setInterval(load, 60000);
    return () => window.clearInterval(refresh);
  }, [load]);

  const mediaUrls = data?.media_urls || [];
  const slideCount = mediaUrls.length + 1;
  const slides = [{ type: "prices" }, ...mediaUrls.map((url) => ({ type: "ad", url }))];
  useEffect(() => {
    setSlideIndex(0);
    if (slideCount <= 1) return undefined;
    const timer = window.setInterval(() => setSlideIndex((index) => (index + 1) % slideCount), (data?.rotation_seconds || 12) * 1000);
    return () => window.clearInterval(timer);
  }, [data?.rotation_seconds, slideCount]);

  const isColdScreen = screenId === "screen-2";
  const hotProducts = (data?.products || []).filter((product) => product.category === "hot");
  const coldProducts = (data?.products || []).filter((product) => product.category === "cold");
  const otherProducts = (data?.products || []).filter((product) => product.category === "other");
  const displayProducts = isColdScreen ? coldProducts : [...hotProducts, ...otherProducts];
  const renderProductRow = (product) => {
    const isHot = product.category === "hot";
    const isSizeActive = (size) => !Array.isArray(product.available_sizes) || product.available_sizes.includes(size);
    return (
      <tr key={product.id} className="border-b border-white/25">
        <td className="text-left py-3 pr-4 font-display text-[clamp(1.05rem,1.35vw,1.9rem)] font-bold uppercase leading-tight">{product.name}</td>
        {isColdScreen ? (
          <td className="text-right py-3 font-bold text-[clamp(1rem,1.25vw,1.7rem)] whitespace-nowrap">{formatTL(product.price)}</td>
        ) : isHot ? (
          ["tall", "grande", "venti"].map((size) => <td key={size} className="text-right py-3 font-bold text-[clamp(0.95rem,1.15vw,1.55rem)] whitespace-nowrap">{isSizeActive(size) ? formatTL(product[`price_${size}`]) : "—"}</td>)
        ) : (
          <td colSpan={3} className="text-right py-3 font-bold text-[clamp(0.95rem,1.15vw,1.55rem)] whitespace-nowrap">{formatTL(product.price)}</td>
        )}
      </tr>
    );
  };
  const slide = slides[slideIndex] || { type: "prices" };
  const rotation = Number(data?.rotation_degrees || 0);
  const isRotated = rotation === 90 || rotation === 270;
  const frameStyle = isRotated
    ? { position: "absolute", width: "100vh", height: "100vw", top: "50%", left: "50%", transform: `translate(-50%, -50%) rotate(${rotation}deg)` }
    : { width: "100vw", height: "100vh", transform: rotation === 180 ? "rotate(180deg)" : undefined };

  return (
    <div className="fixed inset-0 overflow-hidden bg-[#050506] text-white">
      <div style={frameStyle} className="overflow-hidden">
        {error ? (
          <div className="w-full h-full grid place-items-center text-[#E7B09B]"><RefreshCw className="w-8 h-8 mb-3" /><p>{error}</p></div>
        ) : slide.type === "ad" ? (
          <div className="relative w-full h-full bg-[#050506]">
            {isVideo(slide.url) ? (
              <video key={slide.url} src={slide.url} autoPlay muted loop playsInline className="w-full h-full object-cover" />
            ) : (
              <img key={slide.url} src={slide.url} alt="REAL COFFEE reklamı" className="w-full h-full object-cover" />
            )}
            <div className="absolute left-8 bottom-6 rounded-full bg-black/70 px-5 py-2 text-sm font-bold tracking-[0.24em]">REAL COFFEE</div>
          </div>
        ) : (
          <main className="relative w-full h-full overflow-hidden bg-[#050506]">
            <div className="absolute inset-0 bg-[#050506]/85" />
            <div className="relative z-10 w-full h-full px-10 py-7 lg:px-16 lg:py-10 flex flex-col">
              <header className="text-center shrink-0">
                <p className="text-xs tracking-[0.45em] text-[#E7B09B]">REAL COFFEE</p>
                <h1 className="font-display text-5xl lg:text-7xl font-extrabold tracking-[0.18em] mt-1">MENU</h1>
                <div className="h-1 bg-white/90 max-w-2xl mx-auto mt-4" />
              </header>
              <div className="flex-1 min-h-0 mt-8 overflow-hidden pr-2">
                <div className="flex items-center gap-4 mb-5"><span className="h-0.5 bg-white flex-1" /><h2 className="font-display text-[clamp(1.5rem,2.1vw,3rem)] font-extrabold uppercase whitespace-nowrap text-center">{isColdScreen ? "ICED COFFEE & OTHER DRINKS" : "HOT COFFEE & SNACK"}</h2><span className="h-0.5 bg-white flex-1" /></div>
                <table className="w-full border-collapse table-fixed">
                  <thead>
                    <tr className="border-b-2 border-white/80 text-[#E7B09B] uppercase tracking-wider text-[clamp(0.85rem,1.5vw,1.5rem)]">
                      <th className="text-left py-3 pr-4 w-[52%]">Ürün</th>
                      {isColdScreen ? <th className="text-right py-3 w-[48%]">Fiyat</th> : <><th className="text-right py-3 w-[16%]">Tall</th><th className="text-right py-3 w-[16%]">Grande</th><th className="text-right py-3 w-[16%]">Venti</th></>}
                    </tr>
                  </thead>
                  <tbody>
                    {isColdScreen ? coldProducts.map(renderProductRow) : (
                      <>
                        <tr><td colSpan={4} className="pt-3 pb-2 text-center font-display text-[clamp(1.1rem,1.5vw,2.2rem)] font-extrabold tracking-wider">HOT COFFEE</td></tr>
                        {hotProducts.map(renderProductRow)}
                        <tr><td colSpan={4} className="pt-5 pb-2 text-center font-display text-[clamp(1.1rem,1.5vw,2.2rem)] font-extrabold tracking-wider">SNACK</td></tr>
                        {otherProducts.map(renderProductRow)}
                      </>
                    )}
                  </tbody>
                </table>
                {displayProducts.length === 0 && <p className="text-white/60 text-center py-10">Bu ekranda ürün seçilmedi.</p>}
              </div>
              <footer className="text-center shrink-0 pt-5 text-sm tracking-[0.24em] text-[#E7B09B]">TEŞEKKÜRLER • www.realcoffeeturkey.com • @rrealcoffee</footer>
            </div>
          </main>
        )}
      </div>
    </div>
  );
}
