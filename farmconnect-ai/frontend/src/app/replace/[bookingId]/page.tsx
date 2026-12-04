"use client";

import React, { useCallback, useEffect, useState } from "react";
import { useParams, useRouter } from "next/navigation";
import { AlertTriangle, MapPin, Star, UserPlus } from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { useApp } from "@/components/AppProvider";
import { apiFetch } from "@/lib/api";
import { formatDistance, playTapFeedback } from "@/lib/formatters";

interface Candidate {
  worker_user_id: string;
  full_name: string;
  village: string;
  distance_km: number | null;
  total_score: number;
  rating_avg: number;
}

export default function ReplaceWorkerPage() {
  const { bookingId } = useParams<{ bookingId: string }>();
  const router = useRouter();
  const { lang, t, token, numeralScript } = useApp();
  const [candidates, setCandidates] = useState<Candidate[]>([]);
  const [invited, setInvited] = useState<string | null>(null);

  const loadReplacements = useCallback(async () => {
    if (!token) return;
    const bks = await apiFetch<Array<{ id: string; job_id: string }>>("/bookings", { token, lang });
    const bk = bks.find((b) => b.id === bookingId);
    if (!bk) return;
    const m = await apiFetch<{ candidates: Candidate[] }>(`/jobs/${bk.job_id}/matches`, {
      token,
      lang
    });
    setCandidates(m.candidates);
  }, [bookingId, lang, token]);

  useEffect(() => {
    loadReplacements().catch(() => {});
  }, [loadReplacements]);

  const inviteReplacement = async (workerUserId: string) => {
    if (!token) return;
    playTapFeedback("success");
    await apiFetch(`/bookings/${bookingId}/replace`, {
      method: "POST",
      token,
      lang,
      body: JSON.stringify({ replacement_worker_user_id: workerUserId })
    });
    setInvited(workerUserId);
    setTimeout(() => router.push("/jobs"), 900);
  };

  return (
    <AppShell
      title={t("operations.replaceTitle")}
      autoReadText={t("operations.replaceReason")}
      backHref="/jobs"
    >
      <div className="mb-4 p-4 rounded-3xl bg-farm-amberLight border-2 border-farm-amber text-farm-amber font-extrabold flex items-center gap-3">
        <AlertTriangle className="w-7 h-7 shrink-0" />
        <span>{t("operations.replaceReason")}</span>
      </div>

      <div className="space-y-3">
        {candidates.slice(0, 6).map((c) => (
          <div
            key={c.worker_user_id}
            className="p-4 rounded-3xl bg-white dark:bg-gray-900 border-2 border-gray-300 flex items-center justify-between gap-3"
          >
            <div>
              <div className="text-lg font-extrabold">{c.full_name}</div>
              <div className="text-sm text-gray-600 dark:text-gray-300 flex items-center gap-3">
                <span>
                  <MapPin className="inline w-4 h-4 mr-1 text-farm-blue" />
                  {c.village} ({c.distance_km !== null ? formatDistance(c.distance_km, lang, numeralScript) : "?"})
                </span>
                <span className="text-farm-amber font-bold">
                  <Star className="inline w-4 h-4 mr-0.5 fill-current" />
                  {c.rating_avg}
                </span>
              </div>
            </div>

            <button
              type="button"
              disabled={invited === c.worker_user_id}
              onClick={() => inviteReplacement(c.worker_user_id)}
              className="min-h-[56px] px-5 rounded-2xl bg-farm-green text-white font-extrabold flex items-center gap-2"
            >
              <UserPlus className="w-5 h-5" />
              <span>{invited === c.worker_user_id ? t("matching.invited") : t("matching.invite")}</span>
            </button>
          </div>
        ))}
      </div>
    </AppShell>
  );
}
