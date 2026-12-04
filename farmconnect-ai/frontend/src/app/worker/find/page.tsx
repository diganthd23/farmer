"use client";

import React, { useCallback, useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import {
  Banknote,
  Calendar,
  CheckCircle2,
  MapPin,
  Phone,
  Sparkles,
  Utensils,
  Volume2,
  XCircle
} from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { useApp } from "@/components/AppProvider";
import { CropIcon, TaskIcon, WeatherBadge, WorkerVacancyRow } from "@/components/IconKit";
import { apiFetch } from "@/lib/api";
import {
  formatCurrency,
  formatDistance,
  formatRelativeDate,
  playTapFeedback,
  spokenCurrency
} from "@/lib/formatters";
import { createVoiceService } from "@/voice/VoiceService";

interface RecommendedJob {
  job_id: string;
  crop_code: string;
  task_code: string;
  crop_name_en: string;
  crop_name_kn: string;
  crop_name_hi: string;
  task_name_en: string;
  task_name_kn: string;
  task_name_hi: string;
  village: string;
  start_date: string;
  end_date: string;
  wage_amount: number;
  workers_needed: number;
  distance_km: number | null;
  total_score: number;
  reasons: Array<{ icon: string; en: string; kn: string; hi: string }>;
  is_simulated: boolean;
  food_provided: boolean;
}

export default function FindWorkPage() {
  const router = useRouter();
  const { lang, t, token, numeralScript, voiceSpeed } = useApp();
  const [jobs, setJobs] = useState<RecommendedJob[]>([]);
  const [index, setIndex] = useState(0);
  const [loading, setLoading] = useState(true);
  const [appliedMessage, setAppliedMessage] = useState<string | null>(null);
  const [weather, setWeather] = useState<{ rain_warning: boolean; temp_max_c: number | null } | null>(
    null
  );
  const voice = createVoiceService();

  const loadJobs = useCallback(async () => {
    setLoading(true);
    try {
      if (token) {
        const res = await apiFetch<{ items: RecommendedJob[] }>(
          "/workers/me/job-recommendations",
          { token, lang }
        );
        if (res.items.length > 0) {
          setJobs(res.items);
          setLoading(false);
          return;
        }
      }
      // Public fallback list so demo works even before completing profile
      const pub = await apiFetch<{
        items: Array<{
          id: string;
          crop_code: string;
          crop_name: string;
          task_code: string;
          task_name: string;
          village: string;
          start_date: string;
          end_date: string;
          wage_amount: number;
          workers_needed: number;
          is_simulated: boolean;
          food_provided: boolean;
        }>;
      }>(`/jobs?lang=${lang}&status=open`, { lang });
      setJobs(
        pub.items.map((j) => ({
          job_id: j.id,
          crop_code: j.crop_code,
          task_code: j.task_code,
          crop_name_en: j.crop_name,
          crop_name_kn: j.crop_name,
          crop_name_hi: j.crop_name,
          task_name_en: j.task_name,
          task_name_kn: j.task_name,
          task_name_hi: j.task_name,
          village: j.village,
          start_date: j.start_date,
          end_date: j.end_date,
          wage_amount: j.wage_amount,
          workers_needed: j.workers_needed,
          distance_km: 4.5,
          total_score: 88,
          reasons: [
            {
              icon: "map_pin",
              en: "Near Sullia",
              kn: "ಸುಳ್ಯ ಹತ್ತಿರ",
              hi: "सुल्या के पास"
            }
          ],
          is_simulated: j.is_simulated,
          food_provided: j.food_provided
        }))
      );
    } finally {
      setLoading(false);
    }
  }, [lang, token]);

  useEffect(() => {
    loadJobs();
  }, [loadJobs]);

  const current = jobs[index];

  useEffect(() => {
    if (!current) return;
    apiFetch<{ rain_warning: boolean; temp_max_c: number | null }>(
      `/weather?target_date=${current.start_date}`,
      { lang }
    )
      .then(setWeather)
      .catch(() => {});
  }, [current, lang]);

  const cropName = current
    ? lang === "kn"
      ? current.crop_name_kn
      : lang === "hi"
      ? current.crop_name_hi
      : current.crop_name_en
    : "";
  const taskName = current
    ? lang === "kn"
      ? current.task_name_kn
      : lang === "hi"
      ? current.task_name_hi
      : current.task_name_en
    : "";

  const cardReadout = current
    ? `${cropName}, ${taskName}. ${current.village}. ${spokenCurrency(
        current.wage_amount,
        lang
      )}. ${t("workerHome.accept")}?`
    : t("workerHome.noJobs");

  const handleAccept = async () => {
    if (!current) return;
    if (!token) {
      router.push("/auth?role=worker");
      return;
    }
    playTapFeedback("success");
    await apiFetch(`/jobs/${current.job_id}/apply`, {
      method: "POST",
      token,
      lang,
      body: JSON.stringify({ headcount: 1 })
    });
    setAppliedMessage(`${cropName} — ${taskName} ✓`);
    voice.speak(`${t("workerHome.accept")} ✓`, lang, voiceSpeed);
    setIndex((i) => Math.min(jobs.length, i + 1));
  };

  const handleSkip = () => {
    playTapFeedback("tap");
    setAppliedMessage(null);
    setIndex((i) => i + 1);
  };

  return (
    <AppShell
      title={t("workerHome.findWork")}
      autoReadText={cardReadout}
      backHref="/worker"
      onVoiceTranscript={(r) => {
        if (r.command === "accept") handleAccept();
        if (r.command === "reject") handleSkip();
      }}
    >
      {appliedMessage && (
        <div className="mb-3 p-3 rounded-2xl bg-farm-greenLight border-2 border-farm-green text-farm-green font-extrabold text-center">
          {appliedMessage}
        </div>
      )}

      {loading ? (
        <div className="h-80 rounded-3xl bg-gray-200 dark:bg-gray-800 animate-pulse" />
      ) : !current ? (
        <div className="p-8 rounded-3xl bg-white dark:bg-gray-900 border-2 border-gray-300 text-center space-y-4">
          <p className="text-xl font-extrabold">{t("workerHome.noJobs")}</p>
          <button
            type="button"
            onClick={() => setIndex(0)}
            className="min-h-[56px] px-6 rounded-2xl bg-farm-green text-white font-extrabold"
          >
            {t("app.confirm")}
          </button>
        </div>
      ) : (
        <div className="rounded-3xl bg-white dark:bg-gray-900 border-4 border-gray-800 dark:border-gray-700 p-5 shadow-xl space-y-4">
          <div className="flex items-start justify-between gap-2">
            <div className="flex items-center gap-3">
              <div className="w-16 h-16 rounded-2xl bg-farm-greenLight flex items-center justify-center shrink-0">
                <CropIcon code={current.crop_code} className="w-12 h-12" />
              </div>
              <div>
                <h2 className="text-2xl font-extrabold">{cropName}</h2>
                <div className="flex items-center gap-1.5 text-lg font-bold text-farm-green">
                  <TaskIcon code={current.task_code} className="w-5 h-5" />
                  <span>{taskName}</span>
                </div>
              </div>
            </div>

            <button
              type="button"
              onClick={() => voice.speak(cardReadout, lang, voiceSpeed)}
              aria-label={t("app.listen")}
              className="min-w-[52px] min-h-[52px] rounded-2xl bg-farm-blueLight text-farm-blue border-2 border-farm-blue flex items-center justify-center"
            >
              <Volume2 className="w-7 h-7" />
            </button>
          </div>

          {/* Wage + Distance + Date */}
          <div className="grid grid-cols-2 gap-3">
            <div className="p-3 rounded-2xl bg-farm-amberLight border-2 border-farm-amber flex items-center gap-2">
              <Banknote className="w-8 h-8 text-farm-amber shrink-0" />
              <div>
                <div className="text-2xl font-extrabold text-gray-900">
                  {formatCurrency(current.wage_amount, lang, numeralScript)}
                </div>
                <div className="text-xs font-bold text-gray-700">{t("app.perDay")}</div>
              </div>
            </div>

            <div className="p-3 rounded-2xl bg-farm-blueLight border-2 border-farm-blue flex items-center gap-2 min-w-0">
              <MapPin className="w-6 h-6 text-farm-blue shrink-0" />
              <div className="min-w-0">
                <div className="text-base font-extrabold text-gray-900 truncate">{current.village}</div>
                {current.distance_km !== null && (
                  <div className="text-xs font-bold text-gray-700">
                    {formatDistance(current.distance_km, lang, numeralScript)}
                  </div>
                )}
              </div>
            </div>
          </div>

          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="inline-flex items-center gap-2 px-3 py-1.5 rounded-xl bg-gray-100 dark:bg-gray-800 font-bold text-sm">
              <Calendar className="w-5 h-5 text-farm-green" />
              <span>{formatRelativeDate(current.start_date, lang).label}</span>
            </div>

            {weather && (
              <WeatherBadge
                rainWarning={weather.rain_warning}
                tempMax={weather.temp_max_c}
                label={weather.rain_warning ? "Rain" : "Clear"}
              />
            )}

            {current.food_provided && (
              <span className="inline-flex items-center gap-1 px-3 py-1 rounded-xl bg-farm-greenLight text-farm-green font-bold text-sm">
                <Utensils className="w-4 h-4" />
                Food
              </span>
            )}
          </div>

          <WorkerVacancyRow filled={0} total={current.workers_needed} />

          {/* Explainable Match Reasons */}
          <div className="p-3 rounded-2xl bg-gray-50 dark:bg-gray-800 space-y-1">
            <div className="text-xs font-extrabold uppercase tracking-wide text-gray-600 dark:text-gray-300 flex items-center gap-1">
              <Sparkles className="w-4 h-4 text-farm-amber" />
              <span>{Math.round(current.total_score)}% Match</span>
            </div>
            <div className="flex flex-wrap gap-2">
              {current.reasons.map((r, i) => (
                <span
                  key={i}
                  className="text-xs font-bold px-2.5 py-1 rounded-full bg-white dark:bg-gray-900 border border-gray-300"
                >
                  ✓ {lang === "kn" ? r.kn : lang === "hi" ? r.hi : r.en}
                </span>
              ))}
            </div>
          </div>

          {/* Primary Accept / Skip Buttons */}
          <div className="grid grid-cols-2 gap-3 pt-2">
            <button
              type="button"
              onClick={handleSkip}
              className="min-h-[72px] rounded-2xl bg-farm-redLight text-farm-red border-4 border-farm-red font-extrabold text-xl flex flex-col items-center justify-center gap-1"
            >
              <XCircle className="w-8 h-8" />
              <span>{t("workerHome.reject")}</span>
            </button>
            <button
              type="button"
              onClick={handleAccept}
              className="min-h-[72px] rounded-2xl bg-farm-green text-white border-4 border-farm-green font-extrabold text-xl flex flex-col items-center justify-center gap-1 shadow-lg"
            >
              <CheckCircle2 className="w-8 h-8" />
              <span>{t("workerHome.accept")}</span>
            </button>
          </div>

          <div className="flex items-center justify-center gap-2 text-xs text-gray-500">
            <Phone className="w-4 h-4" />
            <span>Exact location & phone shared after farmer confirms</span>
          </div>
        </div>
      )}
    </AppShell>
  );
}
