"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import {
  ArrowLeft,
  Bell,
  Globe,
  HelpCircle,
  Mic,
  MicOff,
  Settings,
  Volume2,
  WifiOff
} from "lucide-react";
import { LANGUAGES } from "@/i18n";
import { playTapFeedback } from "@/lib/formatters";
import { useVoice } from "@/voice/useVoice";
import { VoiceRecognitionResult } from "@/voice/VoiceService";
import { useApp } from "./AppProvider";

interface AppShellProps {
  title: string;
  autoReadText?: string;
  backHref?: string;
  showDemoBadge?: boolean;
  onVoiceTranscript?: (res: VoiceRecognitionResult) => void;
  children: React.ReactNode;
}

export function AppShell({
  title,
  autoReadText,
  backHref,
  showDemoBadge = true,
  onVoiceTranscript,
  children
}: AppShellProps) {
  const router = useRouter();
  const { lang, setLang, t, autoRead, voiceSpeed, isOnline } = useApp();
  const [langMenuOpen, setLangMenuOpen] = useState(false);
  const [voiceFeedback, setVoiceFeedback] = useState<string | null>(null);
  const [clarifyOptions, setClarifyOptions] = useState<string[] | null>(null);

  const handleVoiceResult = (res: VoiceRecognitionResult) => {
    playTapFeedback("success");
    if (res.confidence < 0.45) {
      speak(`${t("app.didYouSay")} ${res.transcript}`);
      setClarifyOptions([res.transcript]);
      return;
    }
    setVoiceFeedback(res.transcript);

    if (onVoiceTranscript) {
      onVoiceTranscript(res);
    }

    switch (res.command) {
      case "find_work":
        router.push("/worker/find");
        break;
      case "post_job":
        router.push("/farmer/post");
        break;
      case "my_jobs":
        router.push("/jobs");
        break;
      case "help":
        router.push("/help");
        break;
      case "go_back":
        if (backHref) router.push(backHref);
        else router.back();
        break;
      case "repeat":
        repeat();
        break;
      case "change_language":
        setLangMenuOpen(true);
        break;
      default:
        break;
    }
  };

  const {
    isListening,
    sttSupported,
    speak,
    speakIfAuto,
    repeat,
    toggleListening
  } = useVoice({
    lang,
    voiceSpeed,
    autoRead,
    onResult: handleVoiceResult,
    onError: () => {
      playTapFeedback("error");
      setVoiceFeedback(t("errors.noMic"));
      speak(t("errors.noMic"));
    }
  });

  useEffect(() => {
    if (autoReadText) {
      speakIfAuto(autoReadText);
    }
  }, [autoReadText, speakIfAuto]);

  return (
    <div className="min-h-screen bg-sunlight-bg text-sunlight-text dark:bg-gray-950 dark:text-gray-100 pb-32">
      {/* Offline Banner */}
      {!isOnline && (
        <div className="bg-farm-amber text-white px-4 py-2 text-center font-bold text-sm flex items-center justify-center gap-2">
          <WifiOff className="w-4 h-4 shrink-0" />
          <span>{t("app.offlineNotice")}</span>
        </div>
      )}

      {/* Top Navigation Bar (2-tier layout at 360px so all icons and title fit with zero clipping) */}
      <header className="sticky top-0 z-30 bg-white/95 dark:bg-gray-900/95 backdrop-blur border-b-2 border-gray-200 dark:border-gray-800 px-3 py-2">
        <div className="max-w-3xl mx-auto space-y-1.5">
          <div className="flex items-center justify-between gap-1">
            <div>
              {backHref && (
                <Link
                  href={backHref}
                  onClick={() => playTapFeedback("tap")}
                  aria-label={t("app.back")}
                  className="min-w-[48px] min-h-[48px] inline-flex items-center justify-center rounded-xl bg-gray-100 dark:bg-gray-800 border-2 border-gray-300 dark:border-gray-700"
                >
                  <ArrowLeft className="w-6 h-6" />
                </Link>
              )}
            </div>

            <div className="flex items-center gap-1">
              <button
                type="button"
                onClick={() => {
                  playTapFeedback("tap");
                  speak(autoReadText || title);
                }}
                aria-label={t("app.listen")}
                className="min-w-[48px] min-h-[48px] inline-flex items-center justify-center rounded-xl bg-farm-blueLight text-farm-blue border-2 border-farm-blue"
              >
                <Volume2 className="w-5 h-5" />
              </button>

              <button
                type="button"
                onClick={() => {
                  playTapFeedback("tap");
                  setLangMenuOpen((v) => !v);
                }}
                aria-label={t("settings.language")}
                className="min-w-[48px] min-h-[48px] inline-flex items-center justify-center rounded-xl bg-gray-100 dark:bg-gray-800 border-2 border-gray-300 dark:border-gray-700"
              >
                <Globe className="w-5 h-5" />
              </button>

              <Link
                href="/notifications"
                onClick={() => playTapFeedback("tap")}
                aria-label={t("operations.notifications")}
                className="min-w-[48px] min-h-[48px] inline-flex items-center justify-center rounded-xl bg-gray-100 dark:bg-gray-800 border-2 border-gray-300 dark:border-gray-700"
              >
                <Bell className="w-5 h-5" />
              </Link>

              <Link
                href="/help"
                onClick={() => playTapFeedback("tap")}
                aria-label={t("app.help")}
                className="min-w-[48px] min-h-[48px] inline-flex items-center justify-center rounded-xl bg-farm-amberLight text-farm-amber border-2 border-farm-amber"
              >
                <HelpCircle className="w-5 h-5" />
              </Link>

              <Link
                href="/settings"
                onClick={() => playTapFeedback("tap")}
                aria-label={t("settings.title")}
                className="min-w-[48px] min-h-[48px] inline-flex items-center justify-center rounded-xl bg-gray-100 dark:bg-gray-800 border-2 border-gray-300 dark:border-gray-700"
              >
                <Settings className="w-5 h-5" />
              </Link>
            </div>
          </div>

          <div className="flex items-center justify-between gap-2">
            <h1 className="text-xl sm:text-2xl font-extrabold leading-tight">{title}</h1>
            {showDemoBadge && (
              <span className="inline-block text-xs font-bold px-2.5 py-0.5 rounded-full bg-farm-amberLight text-farm-amber border border-farm-amber whitespace-nowrap shrink-0">
                {t("app.demoBadge")}
              </span>
            )}
          </div>
        </div>

        {/* Instant Language Switcher Drawer */}
        {langMenuOpen && (
          <div className="max-w-3xl mx-auto mt-2 p-2 rounded-2xl bg-gray-50 dark:bg-gray-800 border-2 border-gray-300 dark:border-gray-700 grid grid-cols-3 gap-2">
            {LANGUAGES.map((item) => (
              <button
                key={item.code}
                type="button"
                onClick={() => {
                  playTapFeedback("success");
                  setLang(item.code);
                  setLangMenuOpen(false);
                }}
                className={`min-h-[52px] rounded-xl font-extrabold text-base border-2 ${
                  lang === item.code
                    ? "bg-farm-green text-white border-farm-green"
                    : "bg-white dark:bg-gray-900 border-gray-300"
                }`}
              >
                {item.nativeName}
              </button>
            ))}
          </div>
        )}
      </header>

      {/* Main Content */}
      <main className="max-w-3xl mx-auto px-3 pt-4">{children}</main>

      {/* Low-Confidence Clarification Strip */}
      {clarifyOptions && (
        <div className="fixed bottom-28 left-3 right-3 z-40 max-w-md mx-auto bg-white dark:bg-gray-900 border-4 border-farm-amber rounded-2xl p-3 shadow-xl">
          <p className="font-bold text-base mb-2">{t("app.didYouSay")}</p>
          <div className="flex gap-2">
            <button
              type="button"
              onClick={() => {
                setClarifyOptions(null);
                setVoiceFeedback(clarifyOptions[0]);
              }}
              className="flex-1 min-h-[52px] rounded-xl bg-farm-green text-white font-bold"
            >
              ✓ {clarifyOptions[0]}
            </button>
            <button
              type="button"
              onClick={() => setClarifyOptions(null)}
              className="min-w-[64px] min-h-[52px] rounded-xl bg-farm-red text-white font-bold"
            >
              ✕
            </button>
          </div>
        </div>
      )}

      {/* Persistent Bottom-Center 72px+ Microphone Dock */}
      <div className="fixed bottom-0 left-0 right-0 z-40 pointer-events-none pb-3 px-4 flex flex-col items-center">
        {voiceFeedback && (
          <div className="pointer-events-auto mb-2 px-4 py-1.5 rounded-full bg-gray-900 text-white text-sm font-bold shadow-lg max-w-xs truncate">
            {voiceFeedback}
          </div>
        )}
        <button
          type="button"
          onClick={() => {
            playTapFeedback("tap");
            toggleListening();
          }}
          aria-label={isListening ? t("app.listening") : t("app.tapToSpeak")}
          className={`pointer-events-auto relative w-20 h-20 min-w-[76px] min-h-[76px] rounded-full shadow-2xl border-4 flex flex-col items-center justify-center transition-transform active:scale-95 ${
            isListening
              ? "bg-farm-red text-white border-white ring-8 ring-red-400/50 animate-pulse"
              : "bg-farm-green text-white border-white"
          }`}
        >
          {sttSupported ? (
            <Mic className="w-9 h-9" />
          ) : (
            <MicOff className="w-8 h-8" />
          )}
          <span className="text-[11px] font-extrabold leading-none mt-0.5">
            {isListening ? "•••" : t("app.speak")}
          </span>
        </button>
      </div>
    </div>
  );
}
