import { useEffect, Fragment } from "react";
import { formatTL, sizeLabel } from "@/lib/api";

const separatorStyle = {
  borderTop: "2px dotted #111",
  margin: "10px 0",
};

const infoLabelStyle = {
  display: "inline-block",
  width: "25mm",
  fontWeight: 700,
};

export default function Receipt({ order, onDone }) {
  useEffect(() => {
    const handler = () => onDone && onDone();
    window.addEventListener("afterprint", handler);
    return () => window.removeEventListener("afterprint", handler);
  }, [onDone]);

  const dt = order.paid_at ? new Date(order.paid_at) : new Date();
  const date = dt.toLocaleDateString("tr-TR");
  const time = dt.toLocaleTimeString("tr-TR", { hour: "2-digit", minute: "2-digit" });
  const receiptNo = (order.id || "").slice(0, 8).toUpperCase();
  const hasDiscount = (order.discount_percent || 0) > 0 && (order.subtotal || 0) > 0;

  return (
    <div id="receipt-print" className="hidden print:block">
      <div style={{ textAlign: "center", marginBottom: 3 }}>
        <img
          src="/real-coffee-cup.png"
          alt="Real Coffee"
          style={{ display: "block", width: "18mm", height: "auto", maxHeight: "22mm", objectFit: "contain", margin: "0 auto 1mm" }}
        />
      </div>
      <div style={{ textAlign: "center", fontWeight: 900, fontSize: 20, letterSpacing: "0.05em", lineHeight: 1.05 }}>
        REAL<br />COFFEE
      </div>
      <div style={{ textAlign: "center", fontWeight: 700, fontSize: 11, marginTop: 4 }}>ADİSYON FİŞİ</div>
      <div style={separatorStyle} />

      <div style={{ fontSize: 11, lineHeight: 1.55, fontWeight: 600 }}>
        <div><span style={infoLabelStyle}>TARİH</span>: {date}</div>
        <div><span style={infoLabelStyle}>SAAT</span>: {time}</div>
        <div><span style={infoLabelStyle}>FİŞ NO</span>: {receiptNo || "-"}</div>
        <div><span style={infoLabelStyle}>KASA</span>: {order.table_name || "-"}</div>
      </div>
      <div style={separatorStyle} />

      <table style={{ width: "100%", tableLayout: "fixed", borderCollapse: "collapse", fontSize: 11, fontWeight: 700 }}>
        <thead>
          <tr>
            <th style={{ width: "56%", textAlign: "left", paddingBottom: 5 }}>ÜRÜN</th>
            <th style={{ width: "14%", textAlign: "center", paddingBottom: 5 }}>ADT</th>
            <th style={{ width: "30%", textAlign: "right", paddingBottom: 5 }}>TUTAR</th>
          </tr>
        </thead>
        <tbody>
          {order.items.map((it) => (
            <Fragment key={it.id}>
              <tr>
                <td style={{ textAlign: "left", verticalAlign: "top", padding: "3px 0", overflowWrap: "anywhere" }}>
                  {it.name}{it.size ? ` (${sizeLabel(it.size)})` : ""}
                </td>
                <td style={{ textAlign: "center", verticalAlign: "top", padding: "3px 0", whiteSpace: "nowrap" }}>{it.qty} x</td>
                <td style={{ textAlign: "right", verticalAlign: "top", padding: "3px 0", whiteSpace: "nowrap" }}>{formatTL(it.unit_price * it.qty)}</td>
              </tr>
              {(it.extras || []).map((ex) => (
                <tr key={it.id + "-" + ex.id}>
                  <td style={{ textAlign: "left", padding: "0 0 2px 5px", fontSize: 10, fontWeight: 600 }} colSpan={3}>
                    + {ex.name} (+{formatTL(ex.price)})
                  </td>
                </tr>
              ))}
            </Fragment>
          ))}
        </tbody>
      </table>

      <div style={separatorStyle} />
      {hasDiscount && (
        <>
          <div style={{ display: "flex", justifyContent: "space-between", fontSize: 11, fontWeight: 700 }}>
            <span>ARA TOPLAM</span>
            <span>{formatTL(order.subtotal)}</span>
          </div>
          <div style={{ display: "flex", justifyContent: "space-between", fontSize: 11, fontWeight: 700, marginTop: 3 }}>
            <span>İNDİRİM (-%{order.discount_percent})</span>
            <span>-{formatTL(order.subtotal - order.total)}</span>
          </div>
          <div style={{ ...separatorStyle, margin: "7px 0" }} />
        </>
      )}
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline", fontWeight: 900, fontSize: 18, marginTop: 4 }}>
        <span>TOPLAM</span>
        <span>{formatTL(order.total)}</span>
      </div>
      <div style={separatorStyle} />
      <div style={{ textAlign: "center", fontWeight: 900, fontSize: 14, marginTop: 9 }}>TEŞEKKÜRLER!</div>
      <div style={{ textAlign: "center", fontSize: 10, fontWeight: 700, marginTop: 5 }}>www.realcoffeeturkey.com</div>
      <div style={{ textAlign: "center", fontSize: 10, fontWeight: 700, marginTop: 3 }}>Instagram: @rrealcoffee</div>
      <div style={{ textAlign: "center", fontSize: 9, marginTop: 7 }}>Bizi tercih ettiğiniz için teşekkür ederiz.</div>
    </div>
  );
}
