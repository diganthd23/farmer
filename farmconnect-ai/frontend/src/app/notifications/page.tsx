"use client";

import React, { useEffect, useState } from "react";
import { Bell, Volume2 } from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { useApp } from "@/components/AppProvider";
import { apiFetch } from "@/lib/api";
import { createVoiceService } from "@/voice/VoiceService";

interface Notif {
  id: string;
  title_key: string;
  body_key: string;
  params: Record<string, unknown>;
  is_important: boolean;
  read: boolean;
}

export default function NotificationsPage() {
  const { lang, t, token, voiceSpeed } = useApp();
  const [items, setItems] = useState<Notif[]>([]);
  const voice = createVoiceService();

  useEffect(() => {
    if (!token) return;
    apiFetch<Notif[]>("/notifications", { token, lang }).then(setItems).catch(() => {});
  }, [lang, token]);

  const formatNotifText = (n: Notif) => {
    const key = n.title_key.split(".")[1] || "alert";
    return `${key}: ${Object.values(n.params).join(" ")}`;
  };

  return (
    <AppShell
      title={t("operations.notifications")}
      autoReadText={t("operations.notifications")}
      backHref="/worker"
    >
      <div className="space-y-3">
        {items.length === 0 ? (
          <div className="p-8 text-center rounded-3xl bg-white dark:bg-gray-900 border-2 border-gray-300 font-bold">
            <Bell className="w-10 h-10 mx-auto mb-2 text-gray-400" />
            <span>0</span>
          </div>
        ) : (
          items.map((n) => {
            const label = formatNotifText(n);
            return (
              <div
                key={n.id}
                className={`p-4 rounded-3xl border-2 flex items-center justify-between gap-3 ${
                  n.is_important
                    ? "bg-farm-amberLight border-farm-amber"
                    : "bg-white dark:bg-gray-900 border-gray-300"
                }`}
              >
                <div className="font-bold">{label}</div>
                <button
                  type="button"
                  onClick={() => voice.speak(label, lang, voiceSpeed)}
                  aria-label={t("app.listen")}
                  className="min-w-[48px] min-h-[48px] rounded-xl bg-farm-blueLight text-farm-blue flex items-center justify-center shrink-0"
                >
                  <Volume2 className="w-6 h-6" />
                </button>
              </div>
            );
          })
        )}
      </div>
    </AppShell>
  );
}
