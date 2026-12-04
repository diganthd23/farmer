"use client";

import React, { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import {
  Banknote,
  Calendar,
  CheckCircle2,
  Mic,
  Sparkles,
  Users,
  XCircle
} from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { useApp } from "@/components/AppProvider";
import { CropIcon, TaskIcon, WeatherBadge } from "@/components/IconKit";
import { apiFetch } from "@/lib/api";
import { formatCurrency, playTapFeedback } from "@/lib/formatters";
import { createVoiceService } from "@/voice/VoiceService";

interface CatalogItem {
  code: string;
  name: string;
  icon_key: string;
}

export default function PostJobPage() {
  const router = useRouter();
  const { lang, t, token, numeralScript, voiceSpeed } = useApp();
  const voice = createVoiceService();

  const [step, setStep] = useState(0); // 0=crop, 1=task, 2=workers, 3=date, 4=wage, 5=equip, 6=confirm
  const [crops, setCrops] = useState<CatalogItem[]>([]);
  const [tasks, setTasks] = useState<CatalogItem[]>([]);

  const tomorrowIso = new Date(Date.now() + 86400000).toISOString().slice(0, 10);
  const todayIso = new Date().toISOString().slice(0, 10);

  const [cropCode, setCropCode] = useState("paddy");
  const [taskCode, setTaskCode] = useState("transplanting");
  const [workersNeeded, setWorkersNeeded] = useState(5);
  const [startDate, setStartDate] = useState(tomorrowIso);
  const [wageAmount, setWageAmount] = useState(600);
  const [equipArrangement, setEquipArrangement] = useState<
    "farmer_provides" | "worker_brings" | "either"
  >("farmer_provides");

  const [voiceInput, setVoiceInput] = useState("");
  const [clarifyQuestion, setClarifyQuestion] = useState<string | null>(null);
  const [weather, setWeather] = useState<{ rain_warning: boolean; temp_max_c: number | null } | null>(
    null
  );
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    apiFetch<CatalogItem[]>(`/catalog/crops?lang=${lang}`, { lang })
      .then(setCrops)
      .catch(() => {});
  }, [lang]);

  useEffect(() => {
    apiFetch<CatalogItem[]>(`/catalog/tasks?lang=${lang}&crop_code=${cropCode}`, { lang })
      .then((ts) => {
        setTasks(ts);
        if (ts.length && !ts.some((item) => item.code === taskCode)) {
          setTaskCode(ts[0].code);
        }
      })
      .catch(() => {});
  }, [cropCode, lang, taskCode]);

  useEffect(() => {
    apiFetch<{ rain_warning: boolean; temp_max_c: number | null }>(
      `/weather?target_date=${startDate}`,
      { lang }
    )
      .then(setWeather)
      .catch(() => {});
  }, [lang, startDate]);

  const parseOneShotSentence = async (sentence: string) => {
    if (!sentence.trim()) return;
    setBusy(true);
    try {
      const res = await apiFetch<{
        fields: {
          crop_code: string | null;
          task_code: string | null;
          workers_needed: number | null;
          start_date: string | null;
          wage_amount: number | null;
        };
        clarifying_question: string | null;
      }>("/voice/parse-intent", {
        method: "POST",
        lang,
        token,
        body: JSON.stringify({ text: sentence, lang, context: "post_job" })
      });
      if (res.fields.crop_code) setCropCode(res.fields.crop_code);
      if (res.fields.task_code) setTaskCode(res.fields.task_code);
      if (res.fields.workers_needed) setWorkersNeeded(res.fields.workers_needed);
      if (res.fields.start_date) setStartDate(res.fields.start_date);
      if (res.fields.wage_amount) setWageAmount(res.fields.wage_amount);
      setClarifyQuestion(res.clarifying_question);
      setStep(6); // Jump straight to Icon Summary & Confirmation
      playTapFeedback("success");
      voice.speak(t("postJob.summaryTitle"), lang, voiceSpeed);
    } finally {
      setBusy(false);
    }
  };

  const publishJob = async () => {
    if (!token) {
      router.push("/auth?role=farmer");
      return;
    }
    setBusy(true);
    try {
      const created = await apiFetch<{ id: string }>("/jobs", {
        method: "POST",
        token,
        lang,
        body: JSON.stringify({
          crop_code: cropCode,
          task_code: taskCode,
          start_date: startDate,
          wage_amount: wageAmount,
          workers_needed: workersNeeded,
          equipment_arrangements:
            taskCode === "tractor_driving"
              ? [{ equipment_code: "tractor", arrangement: equipArrangement, needs_operator: true }]
              : []
        })
      });
      playTapFeedback("success");
      router.push(`/farmer/workers?jobId=${created.id}`);
    } finally {
      setBusy(false);
    }
  };

  const selectedCrop = crops.find((c) => c.code === cropCode);
  const selectedTask = tasks.find((tk) => tk.code === taskCode);

  const stepPrompts = [
    t("postJob.stepCrop"),
    t("postJob.stepTask"),
    t("postJob.stepWorkers"),
    t("postJob.stepDate"),
    t("postJob.stepWage"),
    t("postJob.stepEquip"),
    t("postJob.summaryTitle")
  ];

  return (
    <AppShell
      title={t("postJob.title")}
      autoReadText={stepPrompts[step]}
      backHref="/farmer"
      onVoiceTranscript={(r) => {
        setVoiceInput(r.transcript);
        parseOneShotSentence(r.transcript);
      }}
    >
      {/* One-Shot Spoken / Quick Sentence Box */}
      <div className="mb-4 p-4 rounded-3xl bg-farm-greenLight dark:bg-emerald-950 border-2 border-farm-green space-y-2">
        <div className="flex items-center gap-2 font-extrabold text-sm text-farm-green">
          <Mic className="w-5 h-5 shrink-0" />
          <span>{t("postJob.voiceBanner")}</span>
        </div>
        <div className="flex gap-2">
          <input
            type="text"
            aria-label={t("postJob.voiceBanner")}
            value={voiceInput}
            onChange={(e) => setVoiceInput(e.target.value)}
            placeholder="5 workers for paddy transplanting tomorrow at 600"
            className="flex-1 min-h-[48px] px-3 rounded-xl border-2 border-gray-300 bg-white dark:bg-gray-900 text-base font-semibold"
          />
          <button
            type="button"
            disabled={busy}
            onClick={() => parseOneShotSentence(voiceInput)}
            className="min-w-[80px] min-h-[48px] px-4 rounded-xl bg-farm-green text-white font-extrabold flex items-center justify-center gap-1"
          >
            <Sparkles className="w-5 h-5" />
            <span>Go</span>
          </button>
        </div>
      </div>

      {/* Progress Dots */}
      <div className="flex items-center justify-center gap-2 mb-4">
        {stepPrompts.map((_, idx) => (
          <div
            key={idx}
            className={`h-3.5 rounded-full transition-all ${
              idx === step ? "w-8 bg-farm-green" : idx < step ? "w-3.5 bg-farm-green" : "w-3.5 bg-gray-300"
            }`}
          />
        ))}
      </div>

      {step === 0 && (
        <div className="space-y-3">
          <h2 className="text-xl font-extrabold">{t("postJob.stepCrop")}</h2>
          <div className="grid grid-cols-2 sm:grid-cols-3 gap-3">
            {crops.map((c) => (
              <button
                key={c.code}
                type="button"
                onClick={() => {
                  playTapFeedback("tap");
                  setCropCode(c.code);
                  setStep(1);
                }}
                className={`min-h-[96px] p-3 rounded-3xl flex flex-col items-center justify-center gap-2 font-extrabold ${
                  cropCode === c.code
                    ? "bg-farm-greenLight border-4 border-farm-green text-farm-green"
                    : "bg-white dark:bg-gray-900 border-2 border-gray-300"
                }`}
              >
                <CropIcon code={c.icon_key} className="w-11 h-11" />
                <span className="text-base">{c.name}</span>
              </button>
            ))}
          </div>
        </div>
      )}

      {step === 1 && (
        <div className="space-y-3">
          <h2 className="text-xl font-extrabold">{t("postJob.stepTask")}</h2>
          <div className="grid grid-cols-2 gap-3">
            {tasks.map((tk) => (
              <button
                key={tk.code}
                type="button"
                onClick={() => {
                  playTapFeedback("tap");
                  setTaskCode(tk.code);
                  setStep(2);
                }}
                className={`min-h-[88px] p-3 rounded-3xl flex flex-col items-center justify-center gap-2 font-extrabold ${
                  taskCode === tk.code
                    ? "bg-farm-greenLight border-4 border-farm-green text-farm-green"
                    : "bg-white dark:bg-gray-900 border-2 border-gray-300"
                }`}
              >
                <TaskIcon code={tk.icon_key} className="w-9 h-9" />
                <span className="text-sm text-center">{tk.name}</span>
              </button>
            ))}
          </div>
        </div>
      )}

      {step === 2 && (
        <div className="space-y-4">
          <h2 className="text-xl font-extrabold">{t("postJob.stepWorkers")}</h2>
          <div className="grid grid-cols-3 gap-3">
            {[1, 2, 3, 5, 8, 10].map((n) => (
              <button
                key={n}
                type="button"
                onClick={() => {
                  playTapFeedback("tap");
                  setWorkersNeeded(n);
                  setStep(3);
                }}
                className={`min-h-[80px] rounded-3xl border-3 flex flex-col items-center justify-center font-extrabold text-2xl ${
                  workersNeeded === n
                    ? "bg-farm-green text-white border-farm-green"
                    : "bg-white dark:bg-gray-900 border-2 border-gray-300"
                }`}
              >
                <Users className="w-6 h-6 mb-1" />
                {n}
              </button>
            ))}
          </div>
        </div>
      )}

      {step === 3 && (
        <div className="space-y-4">
          <h2 className="text-xl font-extrabold">{t("postJob.stepDate")}</h2>
          <div className="grid grid-cols-2 gap-3">
            <button
              type="button"
              onClick={() => {
                playTapFeedback("tap");
                setStartDate(todayIso);
              }}
              className={`min-h-[72px] rounded-2xl border-2 font-extrabold text-xl ${
                startDate === todayIso
                  ? "bg-farm-green text-white border-farm-green"
                  : "bg-white dark:bg-gray-900 border-gray-300"
              }`}
            >
              <Calendar className="inline w-6 h-6 mr-2" />
              {t("app.today")}
            </button>
            <button
              type="button"
              onClick={() => {
                playTapFeedback("tap");
                setStartDate(tomorrowIso);
              }}
              className={`min-h-[72px] rounded-2xl border-2 font-extrabold text-xl ${
                startDate === tomorrowIso
                  ? "bg-farm-green text-white border-farm-green"
                  : "bg-white dark:bg-gray-900 border-gray-300"
              }`}
            >
              <Calendar className="inline w-6 h-6 mr-2" />
              {t("app.tomorrow")}
            </button>
          </div>
          <input
            type="date"
            value={startDate}
            onChange={(e) => setStartDate(e.target.value)}
            className="w-full min-h-[56px] px-4 rounded-2xl border-2 border-gray-300 bg-white dark:bg-gray-900 font-bold"
          />
          {weather && (
            <WeatherBadge
              rainWarning={weather.rain_warning}
              tempMax={weather.temp_max_c}
              label={weather.rain_warning ? "Heavy rain forecast — consider shifting" : "Good weather"}
            />
          )}
        </div>
      )}

      {step === 4 && (
        <div className="space-y-4">
          <h2 className="text-xl font-extrabold">{t("postJob.stepWage")}</h2>
          <div className="grid grid-cols-2 gap-3">
            {[500, 600, 750, 900, 1200].map((w) => (
              <button
                key={w}
                type="button"
                onClick={() => {
                  playTapFeedback("tap");
                  setWageAmount(w);
                  setStep(5);
                }}
                className={`min-h-[76px] rounded-3xl border-2 font-extrabold text-2xl flex items-center justify-center gap-2 ${
                  wageAmount === w
                    ? "bg-farm-green text-white border-farm-green"
                    : "bg-white dark:bg-gray-900 border-gray-300"
                }`}
              >
                <Banknote className="w-6 h-6" />
                {formatCurrency(w, lang, numeralScript)}
              </button>
            ))}
          </div>
        </div>
      )}

      {step === 5 && (
        <div className="space-y-3">
          <h2 className="text-xl font-extrabold">{t("postJob.stepEquip")}</h2>
          {(
            [
              ["farmer_provides", t("postJob.farmerProvides")],
              ["worker_brings", t("postJob.workerBrings")],
              ["either", t("postJob.either")]
            ] as const
          ).map(([val, label]) => (
            <button
              key={val}
              type="button"
              onClick={() => {
                playTapFeedback("tap");
                setEquipArrangement(val);
                setStep(6);
              }}
              className={`w-full min-h-[68px] px-5 rounded-2xl border-2 font-extrabold text-lg text-left ${
                equipArrangement === val
                  ? "bg-farm-green text-white border-farm-green"
                  : "bg-white dark:bg-gray-900 border-gray-300"
              }`}
            >
              {label}
            </button>
          ))}
        </div>
      )}

      {step === 6 && (
        <div className="p-5 rounded-3xl bg-white dark:bg-gray-900 border-4 border-farm-green space-y-4">
          <h2 className="text-2xl font-extrabold text-center">{t("postJob.summaryTitle")}</h2>
          {clarifyQuestion && (
            <div className="p-3 rounded-2xl bg-farm-amberLight text-farm-amber font-bold text-sm">
              {clarifyQuestion}
            </div>
          )}

          <div className="grid grid-cols-2 gap-3">
            <div className="p-3 rounded-2xl bg-gray-50 dark:bg-gray-800 flex items-center gap-2 font-extrabold">
              <CropIcon code={cropCode} className="w-9 h-9" />
              <span>{selectedCrop?.name || cropCode}</span>
            </div>
            <div className="p-3 rounded-2xl bg-gray-50 dark:bg-gray-800 flex items-center gap-2 font-extrabold">
              <TaskIcon code={taskCode} className="w-8 h-8" />
              <span>{selectedTask?.name || taskCode}</span>
            </div>
            <div className="p-3 rounded-2xl bg-gray-50 dark:bg-gray-800 flex items-center gap-2 font-extrabold text-xl">
              <Users className="w-7 h-7 text-farm-blue" />
              <span>{workersNeeded}</span>
            </div>
            <div className="p-3 rounded-2xl bg-gray-50 dark:bg-gray-800 flex items-center gap-2 font-extrabold text-xl">
              <Banknote className="w-7 h-7 text-farm-amber" />
              <span>{formatCurrency(wageAmount, lang, numeralScript)}</span>
            </div>
          </div>

          <div className="flex items-center justify-between px-2 font-bold">
            <span>
              <Calendar className="inline w-5 h-5 mr-1 text-farm-green" />
              {startDate}
            </span>
            {weather && (
              <WeatherBadge
                rainWarning={weather.rain_warning}
                tempMax={weather.temp_max_c}
                label={weather.rain_warning ? "Rain" : "Clear"}
              />
            )}
          </div>

          <div className="grid grid-cols-2 gap-3 pt-2">
            <button
              type="button"
              onClick={() => setStep(0)}
              className="min-h-[68px] rounded-2xl bg-farm-redLight text-farm-red border-2 border-farm-red font-extrabold text-lg flex items-center justify-center gap-2"
            >
              <XCircle className="w-7 h-7" />
              {t("app.back")}
            </button>
            <button
              type="button"
              disabled={busy}
              onClick={publishJob}
              className="min-h-[68px] rounded-2xl bg-farm-green text-white font-extrabold text-lg flex items-center justify-center gap-2 shadow-lg"
            >
              <CheckCircle2 className="w-7 h-7" />
              {t("postJob.publish")}
            </button>
          </div>
        </div>
      )}

      {step < 6 && (
        <div className="mt-6 flex gap-3">
          {step > 0 && (
            <button
              type="button"
              onClick={() => setStep((s) => s - 1)}
              className="flex-1 min-h-[60px] rounded-2xl bg-gray-200 dark:bg-gray-800 font-extrabold text-lg"
            >
              {t("app.back")}
            </button>
          )}
          <button
            type="button"
            onClick={() => setStep((s) => s + 1)}
            className="flex-1 min-h-[60px] rounded-2xl bg-farm-green text-white font-extrabold text-lg"
          >
            {t("app.next")}
          </button>
        </div>
      )}
    </AppShell>
  );
}
