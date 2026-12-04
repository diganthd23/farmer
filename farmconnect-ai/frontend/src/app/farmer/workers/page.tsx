"use client";

import React, { Suspense, useCallback, useEffect, useState } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import {
  AlertTriangle,
  CheckCircle2,
  MapPin,
  Star,
  UserPlus,
  Users
} from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { useApp } from "@/components/AppProvider";
import { WorkerVacancyRow } from "@/components/IconKit";
import { apiFetch } from "@/lib/api";
import { formatDistance, playTapFeedback } from "@/lib/formatters";

interface JobSummary {
  id: string;
  crop_name: string;
  task_name: string;
  workers_needed: number;
  workers_filled: number;
  start_date: string;
}

interface Candidate {
  worker_user_id: string;
  full_name: string;
  village: string;
  distance_km: number | null;
  total_score: number;
  breakdown: Record<string, number>;
  reasons: Array<{ icon: string; en: string; kn: string; hi: string }>;
  uncertainty_flags: string[];
  is_mukadam: boolean;
  group_id: string | null;
  group_member_count: number;
  rating_avg: number;
}

interface MatchResponse {
  workers_needed: number;
  matched_headcount: number;
  candidates: Candidate[];
  shortage_diagnostics: Array<{
    code: string;
    en: string;
    kn: string;
    hi: string;
    suggestion_en: string;
    suggestion_kn: string;
    suggestion_hi: string;
  }>;
}

function FarmerWorkersContent() {
  const router = useRouter();
  const params = useSearchParams();
  const initialJobId = params.get("jobId") || "";
  const { lang, t, token, numeralScript } = useApp();

  const [jobs, setJobs] = useState<JobSummary[]>([]);
  const [selectedJobId, setSelectedJobId] = useState(initialJobId);
  const [matchData, setMatchData] = useState<MatchResponse | null>(null);
  const [invitedIds, setInvitedIds] = useState<string[]>([]);
  const [confirmMsg, setConfirmMsg] = useState<string | null>(null);

  useEffect(() => {
    if (!token) return;
    apiFetch<{ items: JobSummary[] }>(`/jobs?lang=${lang}&mine=true`, { token, lang })
      .then((res) => {
        setJobs(res.items);
        if (!selectedJobId && res.items[0]) {
          setSelectedJobId(res.items[0].id);
        }
      })
      .catch(() => {});
  }, [lang, selectedJobId, token]);

  const loadMatches = useCallback(() => {
    if (!token || !selectedJobId) return;
    apiFetch<MatchResponse>(`/jobs/${selectedJobId}/matches`, { token, lang })
      .then(setMatchData)
      .catch(() => {});
  }, [lang, selectedJobId, token]);

  useEffect(() => {
    loadMatches();
  }, [loadMatches]);

  const inviteCandidate = async (c: Candidate) => {
    if (!token || !selectedJobId) return;
    playTapFeedback("success");
    await apiFetch(`/jobs/${selectedJobId}/invite`, {
      method: "POST",
      token,
      lang,
      body: JSON.stringify({
        worker_user_id: c.worker_user_id,
        group_id: c.group_id,
        headcount: c.is_mukadam && c.group_id ? Math.min(c.group_member_count, currentJob?.workers_needed || 1) : 1
      })
    });
    setInvitedIds((prev) => [...prev, c.worker_user_id]);
  };

  const confirmAllAccepted = async () => {
    if (!token || !selectedJobId) return;
    playTapFeedback("success");
    const res = await apiFetch<{ workers_confirmed: number; workers_needed: number }>(
      `/bookings/${selectedJobId}/confirm`,
      { method: "POST", token, lang, body: JSON.stringify({}) }
    );
    setConfirmMsg(`${t("matching.filled")}: ${res.workers_confirmed} / ${res.workers_needed}`);
    router.push("/jobs");
  };

  const currentJob = jobs.find((j) => j.id === selectedJobId);

  return (
    <AppShell title={t("matching.title")} autoReadText={t("matching.title")} backHref="/farmer">
      {jobs.length > 0 && (
        <div className="flex gap-2 overflow-x-auto pb-3">
          {jobs.map((j) => (
            <button
              key={j.id}
              type="button"
              onClick={() => setSelectedJobId(j.id)}
              className={`min-h-[52px] px-4 rounded-2xl border-2 font-bold whitespace-nowrap ${
                j.id === selectedJobId
                  ? "bg-farm-green text-white border-farm-green"
                  : "bg-white dark:bg-gray-900 border-gray-300"
              }`}
            >
              {j.crop_name} • {j.task_name} ({j.workers_filled}/{j.workers_needed})
            </button>
          ))}
        </div>
      )}

      {currentJob && (
        <div className="mb-4 p-4 rounded-3xl bg-white dark:bg-gray-900 border-2 border-gray-300 flex flex-wrap items-center justify-between gap-3">
          <div>
            <div className="font-extrabold text-lg">
              {currentJob.crop_name} — {currentJob.task_name}
            </div>
            <WorkerVacancyRow filled={currentJob.workers_filled} total={currentJob.workers_needed} />
          </div>
          <button
            type="button"
            onClick={confirmAllAccepted}
            className="min-h-[52px] px-4 rounded-2xl bg-farm-green text-white font-extrabold flex items-center gap-2"
          >
            <CheckCircle2 className="w-5 h-5" />
            {t("matching.confirmTeam")}
          </button>
        </div>
      )}

      {confirmMsg && (
        <div className="mb-3 p-3 rounded-2xl bg-farm-greenLight text-farm-green font-extrabold text-center">
          {confirmMsg}
        </div>
      )}

      {matchData && matchData.shortage_diagnostics.length > 0 && (
        <div className="mb-4 p-4 rounded-3xl bg-farm-amberLight border-4 border-farm-amber space-y-2">
          <div className="font-extrabold text-farm-amber flex items-center gap-2">
            <AlertTriangle className="w-6 h-6" />
            <span>{t("matching.noMatches")}</span>
          </div>
          {matchData.shortage_diagnostics.map((s, idx) => (
            <div key={idx} className="text-sm font-bold text-gray-900">
              <p>{lang === "kn" ? s.kn : lang === "hi" ? s.hi : s.en}</p>
              <p className="text-xs text-gray-700 mt-1">
                {lang === "kn" ? s.suggestion_kn : lang === "hi" ? s.suggestion_hi : s.suggestion_en}
              </p>
            </div>
          ))}
        </div>
      )}

      <div className="space-y-3">
        {matchData?.candidates.slice(0, 12).map((c) => {
          const isInvited = invitedIds.includes(c.worker_user_id);
          return (
            <div
              key={c.worker_user_id}
              className="p-4 rounded-3xl bg-white dark:bg-gray-900 border-2 border-gray-300 dark:border-gray-700 shadow-sm space-y-3"
            >
              <div className="flex items-center justify-between gap-2">
                <div>
                  <h3 className="text-lg font-extrabold flex items-center gap-2">
                    <span>{c.full_name}</span>
                    {c.is_mukadam && (
                      <span className="text-xs px-2 py-0.5 rounded-full bg-farm-blueLight text-farm-blue">
                        <Users className="inline w-3.5 h-3.5 mr-1" />
                        Team {c.group_member_count}
                      </span>
                    )}
                  </h3>
                  <div className="text-sm text-gray-600 dark:text-gray-300 flex items-center gap-3">
                    <span>
                      <MapPin className="inline w-4 h-4 mr-1 text-farm-blue" />
                      {c.village} ({c.distance_km !== null ? formatDistance(c.distance_km, lang, numeralScript) : "?"})
                    </span>
                    <span className="font-bold text-farm-amber">
                      <Star className="inline w-4 h-4 mr-0.5 fill-current" />
                      {c.rating_avg}
                    </span>
                  </div>
                </div>

                <div className="text-right">
                  <div className="text-2xl font-extrabold text-farm-green">
                    {Math.round(c.total_score)}%
                  </div>
                  <button
                    type="button"
                    disabled={isInvited}
                    onClick={() => inviteCandidate(c)}
                    className={`mt-1 min-h-[48px] px-4 rounded-2xl font-extrabold flex items-center gap-1.5 ${
                      isInvited
                        ? "bg-gray-200 text-gray-600"
                        : "bg-farm-green text-white"
                    }`}
                  >
                    <UserPlus className="w-5 h-5" />
                    <span>{isInvited ? t("matching.invited") : t("matching.invite")}</span>
                  </button>
                </div>
              </div>

              {/* Why This Worker? */}
              <div className="flex flex-wrap gap-1.5">
                {c.reasons.map((r, i) => (
                  <span
                    key={i}
                    className="text-xs font-bold px-2.5 py-1 rounded-full bg-farm-greenLight text-farm-green"
                  >
                    ✓ {lang === "kn" ? r.kn : lang === "hi" ? r.hi : r.en}
                  </span>
                ))}
                {c.uncertainty_flags.length > 0 && (
                  <span className="text-xs font-bold px-2.5 py-1 rounded-full bg-farm-amberLight text-farm-amber">
                    ⓘ {t("matching.partialWarning")}
                  </span>
                )}
              </div>
            </div>
          );
        })}
      </div>
    </AppShell>
  );
}

export default function FarmerWorkersPage() {
  return (
    <Suspense fallback={<div className="p-6 text-center font-bold">Loading...</div>}>
      <FarmerWorkersContent />
    </Suspense>
  );
}
