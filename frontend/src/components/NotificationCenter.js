import { useEffect, useRef, useState } from "react";
import { Bell, BellRing, CheckCheck, Trash2 } from "lucide-react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Popover, PopoverContent, PopoverTrigger } from "@/components/ui/popover";
import { API, formatTL } from "@/lib/api";
import { playChime } from "@/lib/chime";

const MAX_NOTIFICATIONS = 20;

const formatTime = (value) => {
  try {
    return new Intl.DateTimeFormat("tr-TR", {
      hour: "2-digit",
      minute: "2-digit",
    }).format(new Date(value));
  } catch (_) {
    return "Şimdi";
  }
};

export default function NotificationCenter() {
  const [notifications, setNotifications] = useState([]);
  const [unreadCount, setUnreadCount] = useState(0);
  const previousTablesRef = useRef(new Map());
  const seenEventsRef = useRef(new Set());

  useEffect(() => {
    const token = localStorage.getItem("rc_token");
    if (!token) return undefined;

    const eventSource = new EventSource(`${API}/tables/stream?token=${encodeURIComponent(token)}`);

    const rememberTable = (table) => {
      previousTablesRef.current.set(table.id, {
        itemCount: table.open_item_count || 0,
        total: table.open_total || 0,
      });
    };

    const handleSnapshot = (event) => {
      try {
        const tables = JSON.parse(event.data);
        tables.forEach(rememberTable);
      } catch (_) {
        // Ignore malformed realtime payloads and let the stream reconnect.
      }
    };

    const handleTable = (event) => {
      try {
        const table = JSON.parse(event.data);
        const before = previousTablesRef.current.get(table.id) || { itemCount: 0, total: 0 };
        const current = {
          itemCount: table.open_item_count || 0,
          total: table.open_total || 0,
        };
        rememberTable(table);

        const hasNewItems = current.itemCount > before.itemCount || current.total > before.total;
        if (table.change_source !== "qr" || !hasNewItems) return;

        const eventId = table.change_id || `${table.id}:${table.change_at || current.itemCount}`;
        if (seenEventsRef.current.has(eventId)) return;
        seenEventsRef.current.add(eventId);
        if (seenEventsRef.current.size > 100) {
          seenEventsRef.current.delete(seenEventsRef.current.values().next().value);
        }

        const notification = {
          id: eventId,
          tableId: table.id,
          tableName: table.name,
          itemCount: current.itemCount,
          total: current.total,
          createdAt: table.change_at || new Date().toISOString(),
        };
        setNotifications((items) => [notification, ...items].slice(0, MAX_NOTIFICATIONS));
        setUnreadCount((count) => count + 1);
        toast.message("Yeni QR siparişi geldi", {
          description: `${table.name} • ${current.itemCount} ürün • ${formatTL(current.total)}`,
        });
        playChime();
      } catch (_) {
        // Ignore malformed realtime payloads and keep the staff screen usable.
      }
    };

    eventSource.addEventListener("snapshot", handleSnapshot);
    eventSource.addEventListener("table", handleTable);
    return () => eventSource.close();
  }, []);

  const clearNotifications = () => {
    setNotifications([]);
    setUnreadCount(0);
  };

  const markRead = () => setUnreadCount(0);

  return (
    <Popover onOpenChange={(open) => { if (open) markRead(); }}>
      <PopoverTrigger asChild>
        <Button
          variant="ghost"
          size="sm"
          data-testid="notification-center-btn"
          aria-label={unreadCount > 0 ? `${unreadCount} okunmamış QR bildirimi` : "QR bildirimleri"}
          title="QR bildirimleri"
          className="relative rounded-full h-9 w-9 p-0 text-[#C8664D] hover:bg-[#F2EBE1]"
        >
          {unreadCount > 0 ? <BellRing className="w-4 h-4" /> : <Bell className="w-4 h-4" />}
          {unreadCount > 0 && (
            <Badge
              data-testid="notification-unread-badge"
              className="absolute -right-1 -top-1 min-w-5 h-5 px-1 rounded-full bg-[#C8664D] text-white border-2 border-white text-[10px]"
            >
              {unreadCount > 9 ? "9+" : unreadCount}
            </Badge>
          )}
        </Button>
      </PopoverTrigger>
      <PopoverContent align="end" sideOffset={10} className="w-[min(360px,calc(100vw-2rem))] p-0 border-[#E6DDD1] bg-white overflow-hidden">
        <div className="flex items-center justify-between px-4 py-3 border-b border-[#F2EBE1]">
          <div>
            <p className="font-display font-semibold text-[#2C1F16]">QR Bildirimleri</p>
            <p className="text-[11px] text-[#6B5D54]">Son gelen müşteri siparişleri</p>
          </div>
          <div className="flex items-center gap-1">
            {notifications.length > 0 && (
              <Button
                variant="ghost"
                size="sm"
                data-testid="notification-clear-btn"
                onClick={clearNotifications}
                className="h-8 px-2 text-[#6B5D54] hover:text-[#C8664D] hover:bg-[#FFF4EE]"
                title="Bildirimleri temizle"
              >
                <Trash2 className="w-3.5 h-3.5 mr-1" />
                <span className="text-[11px]">Temizle</span>
              </Button>
            )}
            <CheckCheck className="w-4 h-4 text-[#5F704E]" aria-hidden="true" />
          </div>
        </div>
        <div className="max-h-[min(420px,60vh)] overflow-y-auto">
          {notifications.length === 0 ? (
            <div data-testid="notification-empty-state" className="px-5 py-10 text-center">
              <Bell className="w-7 h-7 mx-auto text-[#C8B9A8]" />
              <p className="mt-3 text-sm font-medium text-[#2C1F16]">Henüz bildirim yok</p>
              <p className="mt-1 text-xs text-[#6B5D54]">QR’dan gelen yeni siparişler burada görünecek.</p>
            </div>
          ) : (
            <ul data-testid="notification-list" className="divide-y divide-[#F2EBE1]">
              {notifications.map((notification) => (
                <li key={notification.id} className="px-4 py-3 hover:bg-[#FFF9F4]">
                  <div className="flex items-start gap-3">
                    <div className="mt-0.5 w-8 h-8 rounded-full bg-[#FFF0E8] text-[#C8664D] flex items-center justify-center shrink-0">
                      <BellRing className="w-4 h-4" />
                    </div>
                    <div className="min-w-0 flex-1">
                      <div className="flex items-start justify-between gap-2">
                        <p className="text-sm font-semibold text-[#2C1F16]">{notification.tableName}</p>
                        <time className="text-[10px] text-[#8A7A6C] shrink-0">{formatTime(notification.createdAt)}</time>
                      </div>
                      <p className="mt-1 text-xs text-[#6B5D54]">
                        {notification.itemCount} ürün • {formatTL(notification.total)}
                      </p>
                      <p className="mt-1 text-[11px] text-[#C8664D] font-medium">Müşteri siparişi bekliyor</p>
                    </div>
                  </div>
                </li>
              ))}
            </ul>
          )}
        </div>
      </PopoverContent>
    </Popover>
  );
}
