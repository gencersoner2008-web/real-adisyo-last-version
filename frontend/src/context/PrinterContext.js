import { createContext, useContext, useEffect, useState, useCallback } from "react";
import {
  isWebUsbSupported, getKnownPrinter, requestPrinter, printOrder, printerName,
} from "@/lib/thermalPrinter";

const PrinterContext = createContext(null);
const PRINTER_IDENTITY_KEY = "rc_printer_identity";

const getIdentity = (device) => ({
  vendorId: device?.vendorId,
  productId: device?.productId,
  serialNumber: device?.serialNumber || "",
});

const saveIdentity = (device) => {
  try { localStorage.setItem(PRINTER_IDENTITY_KEY, JSON.stringify(getIdentity(device))); } catch (_) { /* ignore storage errors */ }
};

const matchesIdentity = (device, saved) => {
  if (!device || !saved) return false;
  if (device.vendorId !== saved.vendorId || device.productId !== saved.productId) return false;
  return !saved.serialNumber || !device.serialNumber || saved.serialNumber === device.serialNumber;
};

export function PrinterProvider({ children }) {
  const [device, setDevice] = useState(null);
  const [ready, setReady] = useState(false);
  const supported = isWebUsbSupported();

  useEffect(() => {
    (async () => {
      if (supported) {
        try {
          const d = await getKnownPrinter();
          if (d) {
            setDevice(d);
            saveIdentity(d);
          }
        } catch (_) { /* ignore */ }
      }
      setReady(true);
    })();
    if (supported) {
      const onDisc = (e) => { if (device && e.device === device) setDevice(null); };
      const onConn = async (e) => {
        try {
          const saved = JSON.parse(localStorage.getItem(PRINTER_IDENTITY_KEY) || "null");
          const candidate = e.device || (await getKnownPrinter());
          if (matchesIdentity(candidate, saved) || !saved) {
            setDevice(candidate);
            saveIdentity(candidate);
          }
        } catch (_) { /* ignore reconnect events */ }
      };
      navigator.usb.addEventListener("disconnect", onDisc);
      navigator.usb.addEventListener("connect", onConn);
      return () => {
        navigator.usb.removeEventListener("disconnect", onDisc);
        navigator.usb.removeEventListener("connect", onConn);
      };
    }
    // eslint-disable-next-line
  }, [supported]);

  const connect = useCallback(async () => {
    const d = await requestPrinter();
    saveIdentity(d);
    setDevice(d);
    return d;
  }, []);

  const disconnect = useCallback(async () => {
    if (device) {
      try { await device.close(); } catch (_) { /* noop */ }
    }
    setDevice(null);
  }, [device]);

  const print = useCallback(async (order) => {
    let targetDevice = device;
    try {
      const saved = JSON.parse(localStorage.getItem(PRINTER_IDENTITY_KEY) || "null");
      const known = await getKnownPrinter();
      if (known && (!saved || matchesIdentity(known, saved))) targetDevice = known;
    } catch (_) { /* use the current device object */ }
    if (!targetDevice) throw new Error("Yazıcı bağlı değil");
    saveIdentity(targetDevice);
    if (targetDevice !== device) setDevice(targetDevice);
    await printOrder(targetDevice, order);
  }, [device]);

  return (
    <PrinterContext.Provider
      value={{
        supported,
        ready,
        connected: !!device,
        deviceName: device ? printerName(device) : null,
        connect,
        disconnect,
        print,
      }}
    >
      {children}
    </PrinterContext.Provider>
  );
}

export const usePrinter = () => useContext(PrinterContext);
