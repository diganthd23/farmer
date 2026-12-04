"use client";

import React, { useState } from "react";
import { useParams, useRouter } from "next/navigation";
import { AlertTriangle, ThumbsDown, ThumbsUp } from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { useApp } from "@/components/AppProvider";
import { apiFetch } from "@/lib/api";
import { playTapFeedback } from "@/lib/formatters";

export default function ReviewsAndDisputePage() {
  const { bookingId } = useParams<{ bookingId: string }>();
  const router = useRouter();
  const { lang, t, token, user } = useApp();
  const [note, setNote] = useState("");
  const [category, setCategory] = useState("wage_delay");
  const [doneMsg, setDoneMsg] = useState<string | null>(null);

  const submitReview = async (isPositive: boolean) => {
    if (!token || !user) return;
    playTapFeedback(isPositive ? "success" : "tap");
    await apiFetch("/reviews", {
      method: "POST",
      token,
      lang,
      body: JSON.stringify({
        booking_id: bookingId,
        target_user_id: user.id,
        is_positive: isPositive,
        voice_note_text: note || null
      })
    });
    setDoneMsg("✓");
    setTimeout(() => router.push("/jobs"), 700);
  };

  const submitDispute = async () => {
    if (!token) return;
    playTapFeedback("error");
    await apiFetch("/disputes", {
      method: "POST",
      token,
      lang,
      body: JSON.stringify({
        booking_id: bookingId,
        category,
        description_text: note || category
      })
    });
    setDoneMsg("Dispute logged ✓");
  };

  return (
    <AppShell
      title={t("operations.rateGood")}
      autoReadText={t("operations.rateGood")}
      backHref="/jobs"
      onVoiceTranscript={(r) => setNote(r.transcript)}
    >
      {doneMsg && (
        <div className="mb-4 p-3 rounded-2xl bg-farm-greenLight text-farm-green font-extrabold text-center">
          {doneMsg}
        </div>
      )}

      <div className="space-y-5 max-w-md mx-auto">
        <div className="grid grid-cols-2 gap-4">
          <button
            type="button"
            onClick={() => submitReview(true)}
            className="min-h-[120px] rounded-3xl bg-farm-greenLight border-4 border-farm-green text-farm-green font-extrabold flex flex-col items-center justify-center gap-2"
          >
            <ThumbsUp className="w-12 h-12" />
            <span>{t("operations.rateGood")}</span>
          </button>

          <button
            type="button"
            onClick={() => submitReview(false)}
            className="min-h-[120px] rounded-3xl bg-farm-redLight border-4 border-farm-red text-farm-red font-extrabold flex flex-col items-center justify-center gap-2"
          >
            <ThumbsDown className="w-12 h-12" />
            <span>{t("operations.rateBad")}</span>
          </button>
        </div>

        <textarea
          value={note}
          onChange={(e) => setNote(e.target.value)}
          rows={3}
          placeholder="Voice or text note..."
          className="w-full p-4 rounded-2xl border-2 border-gray-300 bg-white dark:bg-gray-900 font-semibold"
        />

        <div className="p-4 rounded-3xl bg-farm-amberLight border-2 border-farm-amber space-y-3">
          <div className="font-extrabold text-farm-amber flex items-center gap-2">
            <AlertTriangle className="w-5 h-5" />
            {t("operations.reportIssue")}
          </div>
          <div className="grid grid-cols-2 gap-2">
            {(["wage_delay", "attendance_mismatch", "safety", "other"] as const).map((cat) => (
              <button
                key={cat}
                type="button"
                onClick={() => setCategory(cat)}
                className={`min-h-[48px] px-3 rounded-xl border-2 font-bold text-sm ${
                  category === cat ? "bg-farm-amber text-white border-farm-amber" : "bg-white border-gray-300"
                }`}
              >
                {cat.replace("_", " ")}
              </button>
            ))}
          </div>
          <button
            type="button"
            onClick={submitDispute}
            className="w-full min-h-[52px] rounded-2xl bg-farm-red text-white font-extrabold"
          >
            {t("operations.reportIssue")}
          </button>
        </div>
      </div>
    </AppShell>
  );
}
