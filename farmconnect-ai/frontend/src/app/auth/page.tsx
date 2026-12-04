"use client";

import React, { Suspense, useState } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import { CheckCircle2, Delete, Phone, ShieldCheck } from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { AuthUser, useApp } from "@/components/AppProvider";
import { apiFetch, ApiError } from "@/lib/api";
import { formatDigits, playTapFeedback } from "@/lib/formatters";
import { createVoiceService } from "@/voice/VoiceService";

function AuthPageContent() {
  const router = useRouter();
  const params = useSearchParams();
  const roleParam = params.get("role") || "worker";
  const { lang, t, setAuth, numeralScript, lowLiteracy } = useApp();

  const [step, setStep] = useState<"phone" | "otp" | "consent">("phone");
  const [phone, setPhone] = useState("");
  const [otp, setOtp] = useState("");
  const [devOtp, setDevOtp] = useState<string | null>(null);
  const [pendingAuth, setPendingAuth] = useState<{
    access_token: string;
    refresh_token: string;
    user: AuthUser;
  } | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const voice = createVoiceService();

  const appendDigit = (d: string) => {
    playTapFeedback("tap");
    setErrorMsg(null);
    if (step === "phone" && phone.length < 10) setPhone((p) => p + d);
    if (step === "otp" && otp.length < 4) setOtp((o) => o + d);
  };

  const backspace = () => {
    playTapFeedback("tap");
    if (step === "phone") setPhone((p) => p.slice(0, -1));
    if (step === "otp") setOtp((o) => o.slice(0, -1));
  };

  const handleVoiceDigits = (transcript: string) => {
    const digits = transcript.replace(/\D/g, "");
    if (!digits) return;
    if (step === "phone") {
      setPhone((prev) => (prev + digits).slice(0, 10));
    } else if (step === "otp") {
      setOtp((prev) => (prev + digits).slice(0, 4));
    }
  };

  const requestOtp = async () => {
    if (phone.length !== 10) {
      playTapFeedback("error");
      setErrorMsg(t("auth.phonePrompt"));
      voice.speak(t("auth.phonePrompt"), lang);
      return;
    }
    setBusy(true);
    setErrorMsg(null);
    try {
      const res = await apiFetch<{ dev_otp?: string }>("/auth/request-otp", {
        method: "POST",
        lang,
        body: JSON.stringify({ phone })
      });
      playTapFeedback("success");
      setDevOtp(res.dev_otp || "1234");
      if (res.dev_otp) setOtp(res.dev_otp);
      setStep("otp");
      voice.speak(`${t("auth.otpPrompt")}`, lang);
    } catch (e) {
      playTapFeedback("error");
      setErrorMsg(e instanceof ApiError ? e.message : t("errors.generic"));
    } finally {
      setBusy(false);
    }
  };

  const verifyOtp = async () => {
    if (otp.length !== 4) {
      playTapFeedback("error");
      setErrorMsg(t("auth.otpPrompt"));
      return;
    }
    setBusy(true);
    setErrorMsg(null);
    try {
      const roles = roleParam === "provider" ? ["worker", "provider"] : [roleParam];
      const res = await apiFetch<{
        access_token: string;
        refresh_token: string;
        user: AuthUser;
      }>("/auth/verify-otp", {
        method: "POST",
        lang,
        body: JSON.stringify({
          phone,
          otp,
          roles,
          preferred_lang: lang,
          low_literacy_mode: lowLiteracy
        })
      });
      playTapFeedback("success");
      setPendingAuth(res);
      setStep("consent");
    } catch (e) {
      playTapFeedback("error");
      const msg = e instanceof ApiError ? e.message : t("errors.generic");
      setErrorMsg(msg);
      voice.speak(msg, lang);
    } finally {
      setBusy(false);
    }
  };

  const acceptConsent = async () => {
    if (!pendingAuth) return;
    setBusy(true);
    try {
      const updated = await apiFetch<AuthUser>("/users/me", {
        method: "PATCH",
        token: pendingAuth.access_token,
        lang,
        body: JSON.stringify({ location_consent: true, data_consent: true })
      });
      setAuth(pendingAuth.access_token, pendingAuth.refresh_token, updated);
      playTapFeedback("success");
      if (roleParam === "farmer") {
        router.push("/farmer");
      } else {
        router.push("/profile");
      }
    } catch {
      setAuth(pendingAuth.access_token, pendingAuth.refresh_token, pendingAuth.user);
      router.push(roleParam === "farmer" ? "/farmer" : "/profile");
    } finally {
      setBusy(false);
    }
  };

  const promptText =
    step === "phone"
      ? t("auth.phonePrompt")
      : step === "otp"
      ? t("auth.otpPrompt")
      : t("auth.consentBody");

  return (
    <AppShell
      title={
        step === "phone"
          ? t("auth.phoneTitle")
          : step === "otp"
          ? t("auth.otpTitle")
          : t("auth.consentTitle")
      }
      autoReadText={promptText}
      backHref="/role"
      onVoiceTranscript={(r) => handleVoiceDigits(r.transcript)}
    >
      {errorMsg && (
        <div
          role="alert"
          className="mb-4 p-4 rounded-2xl bg-farm-redLight border-2 border-farm-red text-farm-red font-bold text-center"
        >
          {errorMsg}
        </div>
      )}

      {step !== "consent" ? (
        <div className="max-w-sm mx-auto space-y-4">
          {/* Display Box */}
          <div className="p-4 rounded-3xl bg-white dark:bg-gray-900 border-4 border-gray-800 dark:border-gray-600 text-center">
            <div className="flex items-center justify-center gap-2 text-2xl sm:text-3xl font-extrabold tracking-widest min-h-[44px]">
              <Phone className="w-7 h-7 text-farm-green shrink-0" />
              <span>
                {step === "phone"
                  ? formatDigits(phone || "__________", lang, numeralScript)
                  : formatDigits(otp || "____", lang, numeralScript)}
              </span>
            </div>
            {step === "otp" && devOtp && (
              <div className="mt-2 inline-block px-3 py-1 rounded-full bg-farm-amberLight text-farm-amber font-bold text-sm">
                {t("auth.devOtpBanner")}: {devOtp}
              </div>
            )}
          </div>

          <p className="text-xs text-center text-sunlight-muted dark:text-gray-400">
            {t("auth.phoneNote")}
          </p>

          {/* Large 3x4 Numeric Keypad */}
          <div className="grid grid-cols-3 gap-3">
            {["1", "2", "3", "4", "5", "6", "7", "8", "9"].map((d) => (
              <button
                key={d}
                type="button"
                onClick={() => appendDigit(d)}
                className="min-h-[64px] rounded-2xl bg-white dark:bg-gray-900 border-2 border-gray-300 dark:border-gray-700 text-2xl font-extrabold shadow-sm active:bg-farm-greenLight"
              >
                {formatDigits(d, lang, numeralScript)}
              </button>
            ))}
            <button
              type="button"
              onClick={backspace}
              aria-label="Backspace"
              className="min-h-[64px] rounded-2xl bg-farm-redLight text-farm-red border-2 border-farm-red flex items-center justify-center"
            >
              <Delete className="w-7 h-7" />
            </button>
            <button
              type="button"
              onClick={() => appendDigit("0")}
              className="min-h-[64px] rounded-2xl bg-white dark:bg-gray-900 border-2 border-gray-300 dark:border-gray-700 text-2xl font-extrabold shadow-sm"
            >
              {formatDigits("0", lang, numeralScript)}
            </button>
            <button
              type="button"
              disabled={busy}
              onClick={step === "phone" ? requestOtp : verifyOtp}
              className="min-h-[64px] rounded-2xl bg-farm-green text-white border-2 border-farm-green flex items-center justify-center font-extrabold text-lg"
            >
              <CheckCircle2 className="w-8 h-8" />
            </button>
          </div>

          <button
            type="button"
            disabled={busy}
            onClick={step === "phone" ? requestOtp : verifyOtp}
            className="w-full min-h-[64px] rounded-2xl bg-farm-green text-white font-extrabold text-xl shadow-lg"
          >
            {step === "phone" ? t("auth.sendOtp") : t("auth.verify")}
          </button>
        </div>
      ) : (
        <div className="max-w-md mx-auto bg-white dark:bg-gray-900 border-4 border-farm-green rounded-3xl p-6 space-y-5 text-center">
          <div className="w-20 h-20 mx-auto rounded-2xl bg-farm-greenLight text-farm-green flex items-center justify-center">
            <ShieldCheck className="w-12 h-12" />
          </div>
          <h2 className="text-2xl font-extrabold">{t("auth.consentTitle")}</h2>
          <p className="text-base leading-relaxed">{t("auth.consentBody")}</p>
          <button
            type="button"
            disabled={busy}
            onClick={acceptConsent}
            className="w-full min-h-[64px] rounded-2xl bg-farm-green text-white font-extrabold text-xl flex items-center justify-center gap-2"
          >
            <CheckCircle2 className="w-7 h-7" />
            {t("auth.agreeContinue")}
          </button>
        </div>
      )}
    </AppShell>
  );
}

export default function AuthPage() {
  return (
    <Suspense fallback={<div className="p-6 text-center font-bold">Loading...</div>}>
      <AuthPageContent />
    </Suspense>
  );
}
