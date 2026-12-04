"use client";

import React, { useCallback, useEffect, useState } from "react";
import { Banknote, CheckCircle2, Volume2 } from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { useApp } from "@/components/AppProvider";
import { StatusBadge } from "@/components/IconKit";
import { apiFetch } from "@/lib/api";
import { formatCurrency, playTapFeedback, spokenCurrency } from "@/lib/formatters";
import { createVoiceService } from "@/voice/VoiceService";

interface WageItem {
  id: string;
  booking_id: string;
  worker_user_id: string;
  worker_name: string;
  farmer_name: string;
  crop_name_kn: string;
  crop_name_en: string;
  crop_name_hi: string;
  task_name_kn: string;
  task_name_en: string;
  task_name_hi: string;
  agreed_wage: number;
  days_worked: number;
  advance_paid: number;
  total_due: number;
  payment_status: "paid" | "unpaid";
  payment_method_note: "cash" | "upi";
}

export default function WagesPage() {
  const { lang, t, token, user, numeralScript, voiceSpeed } = useApp();
  const [wages, setWages] = useState<WageItem[]>([]);
  const [bookings, setBookings] = useState<
    Array<{
      id: string;
      crop_name_en: string;
      workers: Array<{ worker_user_id: string; worker_name: string }>;
    }>
  >([]);
  const [selBooking, setSelBooking] = useState("");
  const [selWorker, setSelWorker] = useState("");
  const [daysWorked, setDaysWorked] = useState(1);
  const voice = createVoiceService();

  const loadData = useCallback(() => {
    if (!token) return;
    apiFetch<WageItem[]>("/wages/my", { token, lang }).then(setWages).catch(() => {});
    apiFetch<
      Array<{
        id: string;
        crop_name_en: string;
        workers: Array<{ worker_user_id: string; worker_name: string }>;
      }>
    >("/bookings", { token, lang })
      .then((bks) => {
        setBookings(bks);
        if (bks[0] && !selBooking) {
          setSelBooking(bks[0].id);
          if (bks[0].workers[0]) setSelWorker(bks[0].workers[0].worker_user_id);
        }
      })
      .catch(() => {});
  }, [lang, selBooking, token]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const isFarmer = user?.roles?.includes("farmer");

  const createWageRecord = async () => {
    if (!token || !selBooking || !selWorker) return;
    playTapFeedback("success");
    await apiFetch("/wages/record", {
      method: "POST",
      token,
      lang,
      body: JSON.stringify({
        booking_id: selBooking,
        worker_user_id: selWorker,
        days_worked: daysWorked,
        advance_paid: 0
      })
    });
    loadData();
  };

  const markPaid = async (wageId: string, method: "cash" | "upi") => {
    if (!token) return;
    playTapFeedback("success");
    await apiFetch(`/wages/${wageId}/status`, {
      method: "PATCH",
      token,
      lang,
      body: JSON.stringify({ status: "paid", payment_method_note: method })
    });
    loadData();
  };

  const readReceipt = (w: WageItem) => {
    const statusText = w.payment_status === "paid" ? t("operations.paid") : t("operations.unpaid");
    const msg = `${w.worker_name}. ${spokenCurrency(w.total_due, lang)}. ${statusText}.`;
    voice.speak(msg, lang, voiceSpeed);
  };

  return (
    <AppShell
      title={t("operations.wagesTitle")}
      autoReadText={t("operations.wagesTitle")}
      backHref={isFarmer ? "/farmer" : "/worker"}
    >
      <div className="mb-4 p-3 rounded-2xl bg-farm-amberLight border-2 border-farm-amber text-xs font-extrabold text-farm-amber text-center">
        {t("operations.manualPayNote")}
      </div>

      {/* Quick Wage Record Form for Farmer */}
      {isFarmer && bookings.length > 0 && (
        <div className="mb-5 p-4 rounded-3xl bg-white dark:bg-gray-900 border-2 border-gray-300 space-y-3">
          <div className="grid grid-cols-2 gap-2">
            <select
              value={selBooking}
              onChange={(e) => {
                setSelBooking(e.target.value);
                const found = bookings.find((b) => b.id === e.target.value);
                if (found?.workers[0]) setSelWorker(found.workers[0].worker_user_id);
              }}
              className="min-h-[48px] px-3 rounded-xl border-2 border-gray-300 bg-white dark:bg-gray-800 font-bold text-sm"
            >
              {bookings.map((b) => (
                <option key={b.id} value={b.id}>
                  {b.crop_name_en} ({b.workers.length})
                </option>
              ))}
            </select>
            <input
              type="number"
              min={1}
              value={daysWorked}
              onChange={(e) => setDaysWorked(Number(e.target.value) || 1)}
              className="min-h-[48px] px-3 rounded-xl border-2 border-gray-300 bg-white dark:bg-gray-800 font-bold text-sm"
              aria-label={t("operations.daysWorked")}
            />
          </div>
          <button
            type="button"
            onClick={createWageRecord}
            className="w-full min-h-[52px] rounded-2xl bg-farm-green text-white font-extrabold"
          >
            + {t("operations.wagesTitle")}
          </button>
        </div>
      )}

      <div className="space-y-4">
        {wages.map((w) => {
          const crop = lang === "kn" ? w.crop_name_kn : lang === "hi" ? w.crop_name_hi : w.crop_name_en;
          return (
            <div
              key={w.id}
              className="p-5 rounded-3xl bg-white dark:bg-gray-900 border-4 border-gray-800 dark:border-gray-700 space-y-3"
            >
              <div className="flex items-start justify-between gap-2">
                <div>
                  <div className="text-lg font-extrabold">{w.worker_name}</div>
                  <div className="text-sm text-gray-600 dark:text-gray-300">
                    {crop} • {w.farmer_name}
                  </div>
                </div>
                <button
                  type="button"
                  onClick={() => readReceipt(w)}
                  aria-label={t("app.listen")}
                  className="min-w-[48px] min-h-[48px] rounded-xl bg-farm-blueLight text-farm-blue border-2 border-farm-blue flex items-center justify-center"
                >
                  <Volume2 className="w-6 h-6" />
                </button>
              </div>

              <div className="p-3 rounded-2xl bg-farm-greenLight flex items-center justify-between">
                <span className="font-bold text-gray-800 flex items-center gap-2">
                  <Banknote className="w-7 h-7 text-farm-green" />
                  {t("operations.totalDue")}
                </span>
                <span className="text-3xl font-extrabold text-farm-green">
                  {formatCurrency(w.total_due, lang, numeralScript)}
                </span>
              </div>

              <div className="flex items-center justify-between text-sm font-bold">
                <span>
                  {t("operations.daysWorked")}: {w.days_worked}
                </span>
                <StatusBadge
                  status={w.payment_status}
                  label={
                    w.payment_status === "paid"
                      ? `${t("operations.paid")} (${w.payment_method_note.toUpperCase()})`
                      : t("operations.unpaid")
                  }
                />
              </div>

              {isFarmer && w.payment_status === "unpaid" && (
                <div className="grid grid-cols-2 gap-2 pt-1">
                  <button
                    type="button"
                    onClick={() => markPaid(w.id, "cash")}
                    className="min-h-[52px] rounded-2xl bg-farm-green text-white font-extrabold flex items-center justify-center gap-1"
                  >
                    <CheckCircle2 className="w-5 h-5" />
                    Cash
                  </button>
                  <button
                    type="button"
                    onClick={() => markPaid(w.id, "upi")}
                    className="min-h-[52px] rounded-2xl bg-farm-blue text-white font-extrabold flex items-center justify-center gap-1"
                  >
                    <CheckCircle2 className="w-5 h-5" />
                    UPI
                  </button>
                </div>
              )}
            </div>
          );
        })}
      </div>
    </AppShell>
  );
}
