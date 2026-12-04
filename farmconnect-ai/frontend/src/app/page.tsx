"use client";

import React from "react";
import { useRouter } from "next/navigation";
import { Sprout, Volume2 } from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { useApp } from "@/components/AppProvider";
import { LANGUAGES, SupportedLang } from "@/i18n";
import { playTapFeedback } from "@/lib/formatters";
import { createVoiceService } from "@/voice/VoiceService";

export default function LanguageSplashPage() {
  const router = useRouter();
  const { lang, setLang, t } = useApp();
  const voice = createVoiceService();

  const pickLanguage = (code: SupportedLang, spokenSample: string) => {
    playTapFeedback("success");
    setLang(code);
    voice.speak(spokenSample, code, 0.95);
    router.push("/role");
  };

  return (
    <AppShell
      title={t("app.name")}
      autoReadText={t("langPicker.autoReadPrompt")}
      showDemoBadge
    >
      <div className="flex flex-col items-center text-center gap-5 py-4">
        <div className="w-24 h-24 rounded-3xl bg-farm-green text-white flex items-center justify-center shadow-lg">
          <Sprout className="w-14 h-14" />
        </div>
        <div>
          <h2 className="text-2xl sm:text-3xl font-extrabold">{t("langPicker.title")}</h2>
          <p className="text-base text-sunlight-muted dark:text-gray-300 mt-1">
            {t("app.tagline")}
          </p>
        </div>

        <div className="w-full max-w-md grid grid-cols-1 gap-4">
          {LANGUAGES.map((item) => {
            const sample =
              item.code === "kn"
                ? "ಕನ್ನಡ ಆಯ್ಕೆಮಾಡಲಾಗಿದೆ"
                : item.code === "hi"
                ? "हिंदी चुनी गई है"
                : "English selected";
            return (
              <div
                key={item.code}
                className={`flex items-stretch rounded-3xl border-4 overflow-hidden shadow-md ${
                  lang === item.code
                    ? "border-farm-green bg-farm-greenLight dark:bg-emerald-950"
                    : "border-gray-300 bg-white dark:bg-gray-900 dark:border-gray-700"
                }`}
              >
                <button
                  type="button"
                  onClick={() => pickLanguage(item.code, sample)}
                  className="flex-1 min-h-[80px] px-6 py-4 text-left flex items-center justify-between"
                >
                  <span className="text-2xl sm:text-3xl font-extrabold">{item.nativeName}</span>
                  <span className="text-sm font-bold px-3 py-1 rounded-full bg-farm-green text-white">
                    ✓
                  </span>
                </button>
                <button
                  type="button"
                  onClick={() => {
                    playTapFeedback("tap");
                    voice.speak(item.nativeName, item.code, 0.95);
                  }}
                  aria-label={`${t("app.listen")} ${item.nativeName}`}
                  className="min-w-[72px] bg-farm-blueLight text-farm-blue border-l-2 border-gray-300 flex items-center justify-center"
                >
                  <Volume2 className="w-8 h-8" />
                </button>
              </div>
            );
          })}
        </div>
      </div>
    </AppShell>
  );
}
