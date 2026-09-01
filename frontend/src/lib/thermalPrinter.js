// Minimal ESC/POS 80mm thermal-printer helper using WebUSB.
// Supported in Chrome/Edge/Opera on HTTPS. Falls back cleanly if unsupported.

// ---- CP857 (Turkish) encoding table ----
// Maps unicode -> single byte in CP857. Non-mapped chars fall back to '?'.
const CP857 = {
  "Ç": 0x80, "ü": 0x81, "é": 0x82, "â": 0x83, "ä": 0x84, "à": 0x85, "å": 0x86,
  "ç": 0x87, "ê": 0x88, "ë": 0x89, "è": 0x8A, "ï": 0x8B, "î": 0x8C, "ı": 0x8D,
  "Ä": 0x8E, "Å": 0x8F, "É": 0x90, "æ": 0x91, "Æ": 0x92, "ô": 0x93, "ö": 0x94,
  "ò": 0x95, "û": 0x96, "ù": 0x97, "İ": 0x98, "Ö": 0x99, "Ü": 0x9A, "¢": 0x9B,
  "£": 0x9C, "¥": 0x9D, "Ş": 0x9E, "ş": 0x9F, "á": 0xA0, "í": 0xA1, "ó": 0xA2,
  "ú": 0xA3, "ñ": 0xA4, "Ñ": 0xA5, "Ğ": 0xA6, "ğ": 0xA7, "¿": 0xA8, "®": 0xA9,
  "°": 0xF8, "€": 0xD5,
};

const encodeCP857 = (text) => {
  const bytes = [];
  for (const ch of text) {
    const code = ch.charCodeAt(0);
    if (code < 0x80) {
      bytes.push(code);
    } else if (CP857[ch] !== undefined) {
      bytes.push(CP857[ch]);
    } else {
      bytes.push(0x3F); // '?'
    }
  }
  return new Uint8Array(bytes);
};

// ---- ESC/POS command shortcuts ----
const ESC = 0x1B, GS = 0x1D, LF = 0x0A;
const CMD = {
  init: () => new Uint8Array([ESC, 0x40]),
  charset_cp857: () => new Uint8Array([ESC, 0x74, 13]), // code page CP857
  font: (n) => new Uint8Array([ESC, 0x4D, n]), // 0 = Font A, 1 = compact Font B
  align: (n) => new Uint8Array([ESC, 0x61, n]), // 0 left, 1 center, 2 right
  bold: (on) => new Uint8Array([ESC, 0x45, on ? 1 : 0]),
  size: (w, h) => new Uint8Array([GS, 0x21, ((w & 0x0F) << 4) | (h & 0x0F)]),
  leftMargin: (dots) => new Uint8Array([GS, 0x4C, dots & 0xFF, (dots >> 8) & 0xFF]),
  raster: (widthBytes, height) => new Uint8Array([GS, 0x76, 0x30, 0x00, widthBytes & 0xFF, (widthBytes >> 8) & 0xFF, height & 0xFF, (height >> 8) & 0xFF]),
  feed: (n) => new Uint8Array([ESC, 0x64, n]),
  cut: () => new Uint8Array([GS, 0x56, 0x00]),
  lf: () => new Uint8Array([LF]),
};

const concat = (chunks) => {
  const total = chunks.reduce((s, c) => s + c.length, 0);
  const out = new Uint8Array(total);
  let off = 0;
  for (const c of chunks) { out.set(c, off); off += c.length; }
  return out;
};

const line = (text = "") => concat([encodeCP857(text), CMD.lf()]);

const loadLogoRaster = async () => {
  if (typeof document === "undefined") return null;
  try {
    const image = new Image();
    image.src = "/real-coffee-cup.png";
    await new Promise((resolve, reject) => {
      image.onload = resolve;
      image.onerror = reject;
    });
    const targetWidth = 96;
    const targetHeight = Math.max(1, Math.round(targetWidth * image.height / image.width));
    const canvas = document.createElement("canvas");
    canvas.width = targetWidth;
    canvas.height = targetHeight;
    const context = canvas.getContext("2d");
    context.fillStyle = "#fff";
    context.fillRect(0, 0, targetWidth, targetHeight);
    context.drawImage(image, 0, 0, targetWidth, targetHeight);
    const pixels = context.getImageData(0, 0, targetWidth, targetHeight).data;
    const widthBytes = Math.ceil(targetWidth / 8);
    const bitmap = new Uint8Array(widthBytes * targetHeight);
    for (let y = 0; y < targetHeight; y += 1) {
      for (let x = 0; x < targetWidth; x += 1) {
        const offset = (y * targetWidth + x) * 4;
        const brightness = (pixels[offset] + pixels[offset + 1] + pixels[offset + 2]) / 3;
        if (brightness < 170) bitmap[y * widthBytes + Math.floor(x / 8)] |= 0x80 >> (x % 8);
      }
    }
    return concat([CMD.raster(widthBytes, targetHeight), bitmap, CMD.lf()]);
  } catch (_) {
    return null;
  }
};

// 36 characters at compact Font B for 55-57mm paper; body offset is configured separately.
const WIDTH = 36;
const padRight = (s, n) => (s.length >= n ? s.slice(0, n) : s + " ".repeat(n - s.length));
const padLeft = (s, n) => (s.length >= n ? s.slice(0, n) : " ".repeat(n - s.length) + s);
const dashes = (ch = "-") => ch.repeat(WIDTH);

const sizeLabel = (s) => {
  if (!s) return "";
  if (s === "tall") return "Tall";
  if (s === "grande") return "Grande";
  if (s === "venti") return "Venti";
  if (s === "standart") return "Standart";
  return s;
};

const fmtTL = (n) => {
  // Use '₺' but printer likely lacks it; render as "TL" for max compatibility.
  const v = (n || 0).toFixed(2);
  return v + " TL";
};

// ---- Build ESC/POS payload for a paid order ----
export const buildReceipt = async (order) => {
  const dt = order.paid_at ? new Date(order.paid_at) : new Date();
  const date = dt.toLocaleDateString("tr-TR");
  const time = dt.toLocaleTimeString("tr-TR", { hour: "2-digit", minute: "2-digit" });
  const receiptNo = (order.id || "").slice(0, 8).toUpperCase();
  const parts = [];
  const logo = await loadLogoRaster();

  parts.push(CMD.init(), CMD.charset_cp857(), CMD.font(1), CMD.size(0, 0));
  if (logo) parts.push(CMD.align(1), logo);

  // Centered, high-contrast header for compact 55-57mm paper.
  parts.push(CMD.align(1), CMD.bold(true), CMD.size(0, 1));
  parts.push(line("REAL COFFEE"));
  parts.push(CMD.size(0, 0), line("ADISYON FISI"));
  parts.push(line(dashes()));

  // Keep the approved centered brand header untouched; shift only the receipt body 7.5mm right.
  parts.push(CMD.align(1), CMD.leftMargin(60), CMD.bold(true));
  parts.push(line("TARIH : " + date));
  parts.push(line("SAAT  : " + time));
  parts.push(line("FIS NO: " + (receiptNo || "-")));
  parts.push(line("KASA  : " + (order.table_name || "-")));
  parts.push(line(dashes()));

  // Three compact columns: product, quantity, amount.
  parts.push(line(padRight("URUN", 20) + padLeft("ADT", 4) + padLeft("TUTAR", 12)));
  parts.push(line(dashes()));

  for (const it of order.items || []) {
    const name = it.name + (it.size ? " (" + sizeLabel(it.size) + ")" : "");
    let rest = name;
    const first = rest.slice(0, 20);
    rest = rest.slice(20);
    parts.push(line(padRight(first, 20) + padLeft(String(it.qty) + "x", 4) + padLeft(fmtTL(it.unit_price * it.qty), 12)));
    while (rest.length > 0) {
      parts.push(line(padRight(rest.slice(0, 20), 20)));
      rest = rest.slice(20);
    }
    for (const ex of it.extras || []) {
      parts.push(line(padRight("+ " + ex.name, 20)));
    }
  }

  parts.push(line(dashes()));

  const hasDiscount = (order.discount_percent || 0) > 0 && (order.subtotal || 0) > 0;
  if (hasDiscount) {
    const discount = (order.subtotal || 0) - (order.total || 0);
    parts.push(line(padRight("ARA TOPLAM", 20) + padLeft(fmtTL(order.subtotal), 16)));
    parts.push(line(padRight("INDIRIM (-%" + order.discount_percent + ")", 20) + padLeft("-" + fmtTL(discount), 16)));
    parts.push(line(dashes()));
  }

  // Total and brand footer stay centered with the default zero margin.
  parts.push(CMD.leftMargin(0), CMD.align(1), CMD.bold(true), CMD.size(0, 1));
  parts.push(line(padRight("TOPLAM", 18) + padLeft(fmtTL(order.total), 18)));
  // Restore the centered default for the approved total/footer brand block.
  parts.push(CMD.size(0, 0), CMD.leftMargin(0), CMD.align(1));
  parts.push(line(dashes()));
  parts.push(line("TESekkURLER!"));
  parts.push(line("www.realcoffee.com.tr"));
  parts.push(line("Instagram: @realcoffee.tr"));
  parts.push(CMD.feed(4), CMD.cut());

  return concat(parts);
};

// ---- WebUSB connection helpers ----
const findBulkOutInConfiguration = (configuration) => {
  for (const iface of configuration?.interfaces || []) {
    for (const alt of iface.alternates || []) {
      const ep = alt.endpoints?.find((e) => e.direction === "out" && e.type === "bulk");
      if (ep) {
        return {
          configurationValue: configuration.configurationValue,
          interfaceNumber: iface.interfaceNumber,
          alternateSetting: alt.alternateSetting,
          endpointNumber: ep.endpointNumber,
        };
      }
    }
  }
  return null;
};

const findBulkOutEndpoint = (device) => findBulkOutInConfiguration(device.configuration);

const findBulkOutConfiguration = (device) => {
  for (const configuration of device.configurations || []) {
    const target = findBulkOutInConfiguration(configuration);
    if (target) return target;
  }
  return null;
};

const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

const openDevice = async (device) => {
  const openAndConfigure = async () => {
    if (!device.opened) await device.open();
    const descriptor = findBulkOutConfiguration(device);
    if (!descriptor) throw new Error("ZJ-5890K için bulk-out endpoint bulunamadı");
    if (!device.configuration || device.configuration.configurationValue !== descriptor.configurationValue) {
      await device.selectConfiguration(descriptor.configurationValue);
    }
    return descriptor;
  };

  await openAndConfigure();
  let target = findBulkOutEndpoint(device);
  if (!target) throw new Error("ZJ-5890K yazıcı endpoint'i bulunamadı");

  try {
    await device.claimInterface(target.interfaceNumber);
  } catch (firstError) {
    // Edge can retain a stale claim after reconnecting a receipt printer.
    try { await device.releaseInterface(target.interfaceNumber); } catch (_) { /* already released */ }
    try { if (device.opened) await device.close(); } catch (_) { /* reopen below */ }
    try {
      await openAndConfigure();
      target = findBulkOutEndpoint(device);
      if (!target) throw new Error("Yazıcı endpoint'i bulunamadı");
      await device.claimInterface(target.interfaceNumber);
    } catch (retryError) {
      const detail = retryError?.message || firstError?.message || "bilinmeyen bağlantı hatası";
      throw new Error("Yazıcı arayüzü açılamadı. Edge'de yazıcıyı yeniden bağlayın. " + detail);
    }
  }

  if (target.alternateSetting !== 0) {
    await device.selectAlternateInterface(target.interfaceNumber, target.alternateSetting);
  }
  return target;
};

export const isWebUsbSupported = () => typeof navigator !== "undefined" && !!navigator.usb;

export const getKnownPrinter = async () => {
  if (!isWebUsbSupported()) return null;
  const devices = await navigator.usb.getDevices();
  return devices[0] || null;
};

export const requestPrinter = async () => {
  if (!isWebUsbSupported()) throw new Error("Tarayıcınız WebUSB desteklemiyor. Lütfen Chrome/Edge kullanın.");
  const device = await navigator.usb.requestDevice({
    filters: [{ classCode: 7 }, {}],
  });
  return device;
};

export const printOrder = async (device, order) => {
  const target = await openDevice(device);
  const data = await buildReceipt(order);
  // Send in ~2KB chunks to be safe with some printers
  const chunkSize = 2048;
  for (let i = 0; i < data.length; i += chunkSize) {
    const chunk = data.slice(i, i + chunkSize);
    let sent = false;
    let lastError = null;
    for (let attempt = 0; attempt < 2 && !sent; attempt += 1) {
      try {
        await device.transferOut(target.endpointNumber, chunk);
        sent = true;
      } catch (error) {
        lastError = error;
        if (attempt === 0) await sleep(120);
      }
    }
    if (!sent) throw lastError || new Error("Yazıcı veriyi kabul etmedi");
  }
};

export const printerName = (device) =>
  device?.productName || device?.manufacturerName || `USB ${device?.vendorId?.toString(16)}:${device?.productId?.toString(16)}`;
