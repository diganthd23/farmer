"use client";

import React, { useState } from "react";
import { useRouter } from "next/navigation";
import { AlertTriangle, CheckCircle2, Globe, Moon, Sun, Trash2, Volume2 } from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { useApp } from "@/components/AppProvider";
import { LANGUAGES } from "@/i18n";
import { apiFetch } from "@/lib/api";
import { playTapFeedback } from "@/lib/formatters";
import { useVoice } from "@/voice/useVoice";

export default function SettingsPage() {
  const router = useRouter();
  const {
    lang,
    setLang,
    t,
    token,
    logout,
    lowLiteracy,
    setLowLiteracy,
    autoRead,
    setAutoRead,
    voiceSpeed,
    setVoiceSpeed,
    theme,
    setTheme,
    numeralScript,
    setNumeralScript
  } = useApp();

  const { hasLangVoice, sttSupported } = useVoice({ lang });
  const [confirmDelete, setConfirmDelete] = useState(false);

  const patchUser = (body: Record<string, unknown>) => {
    if (!token) return;
    apiFetch("/users/me", {
      method: "PATCH",
      token,
      lang,
      body: JSON.stringify(body)
    }).catch(() => {});
  };

  const handleDeleteAccount = async () => {
    if (token) {
      await apiFetch("/users/me", { method: "DELETE", token, lang }).catch(() => {});
    }
    logout();
    router.push("/");
  };

  return (
    <AppShell title={t("settings.title")} autoReadText={t("settings.title")} backHref="/role">
      <div className="space-y-4 max-w-lg mx-auto">
        <div className="p-4 rounded-3xl bg-white dark:bg-gray-900 border-2 border-gray-300 dark:border-gray-700 space-y-3">
          <div className="font-extrabold flex items-center gap-2">
            <Globe className="w-5 h-5 text-farm-green" />
            {t("settings.language")}
          </div>
          <div className="grid grid-cols-3 gap-2">
            {LANGUAGES.map((l) => (
              <button
                key={l.code}
                type="button"
                onClick={() => {
                  playTapFeedback("tap");
                  setLang(l.code);
                }}
                className={`min-h-[56px] rounded-2xl border-2 font-extrabold ${
                  lang === l.code
                    ? "bg-farm-green text-white border-farm-green"
                    : "bg-gray-50 dark:bg-gray-800 border-gray-300"
                }`}
              >
                {l.nativeName}
              </button>
            ))}
          </div>
          <p className="text-xs text-sunlight-muted dark:text-gray-400">
            {t("settings.tuluNote")}
            {(!hasLangVoice || !sttSupported) && " (Browser speech engine limited on this device)"}
          </p>
        </div>

        <button
          type="button"
          onClick={() => {
            const next = !autoRead;
            playTapFeedback("tap");
            setAutoRead(next);
            patchUser({ auto_read: next });
          }}
          className="w-full min-h-[64px] px-5 rounded-3xl bg-white dark:bg-gray-900 border-2 border-gray-300 dark:border-gray-700 flex items-center justify-between font-extrabold"
        >
          <span className="flex items-center gap-2">
            <Volume2 className="w-6 h-6 text-farm-blue" />
            {t("settings.autoRead")}
          </span>
          <span className={autoRead ? "text-farm-green" : "text-gray-400"}>
            {autoRead ? "ON" : "OFF"}
          </span>
        </button>

        <button
          type="button"
          onClick={() => {
            const next = !lowLiteracy;
            playTapFeedback("tap");
            setLowLiteracy(next);
            patchUser({ low_literacy_mode: next });
          }}
          className="w-full min-h-[64px] px-5 rounded-3xl bg-white dark:bg-gray-900 border-2 border-gray-300 dark:border-gray-700 flex items-center justify-between font-extrabold"
        >
          <span className="flex items-center gap-2">
            <CheckCircle2 className="w-6 h-6 text-farm-green" />
            {t("settings.lowLiteracy")}
          </span>
          <span className={lowLiteracy ? "text-farm-green" : "text-gray-400"}>
            {lowLiteracy ? "ON" : "OFF"}
          </span>
        </button>

        <button
          type="button"
          onClick={() => {
            const next = numeralScript === "native" ? "latin" : "native";
            playTapFeedback("tap");
            setNumeralScript(next);
            patchUser({ numeral_script: next });
          }}
          className="w-full min-h-[64px] px-5 rounded-3xl bg-white dark:bg-gray-900 border-2 border-gray-300 dark:border-gray-700 flex items-center justify-between font-extrabold"
        >
          <span>{t("settings.numerals")}</span>
          <span className="text-farm-green">{numeralScript === "native" ? "೧೨೩" : "123"}</span>
        </button>

        <button
          type="button"
          onClick={() => {
            const next = theme === "sunlight" ? "dark" : "sunlight";
            playTapFeedback("tap");
            setTheme(next);
            patchUser({ theme: next });
          }}
          className="w-full min-h-[64px] px-5 rounded-3xl bg-white dark:bg-gray-900 border-2 border-gray-300 dark:border-gray-700 flex items-center justify-between font-extrabold"
        >
          <span className="flex items-center gap-2">
            {theme === "sunlight" ? <Sun className="w-6 h-6 text-farm-amber" /> : <Moon className="w-6 h-6" />}
            {t("settings.theme")}
          </span>
          <span>{theme === "sunlight" ? t("settings.sunlight") : t("settings.dark")}</span>
        </button>

        <div className="p-4 rounded-3xl bg-white dark:bg-gray-900 border-2 border-gray-300 dark:border-gray-700 space-y-2">
          <div className="font-extrabold">{t("settings.voiceSpeed")}</div>
          <div className="grid grid-cols-3 gap-2">
            {[
              { label: "0.8x", val: 0.8 },
              { label: "1.0x", val: 0.95 },
              { label: "1.2x", val: 1.2 }
            ].map((sp) => (
              <button
                key={sp.label}
                type="button"
                onClick={() => {
                  playTapFeedback("tap");
                  setVoiceSpeed(sp.val);
                  patchUser({ voice_speed: sp.val });
                }}
                className={`min-h-[52px] rounded-2xl border-2 font-bold ${
                  Math.abs(voiceSpeed - sp.val) < 0.05
                    ? "bg-farm-green text-white border-farm-green"
                    : "border-gray-300"
                }`}
              >
                {sp.label}
              </button>
            ))}
          </div>
        </div>

        <div className="pt-2">
          {!confirmDelete ? (
            <button
              type="button"
              onClick={() => setConfirmDelete(true)}
              className="w-full min-h-[64px] rounded-3xl bg-farm-redLight text-farm-red border-2 border-farm-red font-extrabold flex items-center justify-center gap-2"
            >
              <Trash2 className="w-6 h-6" />
              {t("settings.deleteAccount")}
            </button>
          ) : (
            <div className="p-4 rounded-3xl bg-farm-redLight border-4 border-farm-red space-y-3 text-center">
              <p className="font-extrabold text-farm-red flex items-center justify-center gap-2">
                <AlertTriangle className="w-6 h-6" />
                {t("settings.deleteConfirm")}
              </p>
              <div className="flex gap-3">
                <button
                  type="button"
                  onClick={() => setConfirmDelete(false)}
                  className="flex-1 min-h-[56px] rounded-2xl bg-white font-extrabold"
                >
                  {t("app.no")}
                </button>
                <button
                  type="button"
                  onClick={handleDeleteAccount}
                  className="flex-1 min-h-[56px] rounded-2xl bg-farm-red text-white font-extrabold"
                >
                  {t("app.yes")}
                </button>
              </div>
            </div>
          )}
        </div>
      </div>
    </AppShell>
  );
}
