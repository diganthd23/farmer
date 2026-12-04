"use client";

import React, { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import {
  Calendar,
  CheckCircle2,
  ClipboardCheck,
  MapPin,
  Phone,
  RefreshCw,
  Star,
  XCircle
} from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { useApp } from "@/components/AppProvider";
import { CropIcon, StatusBadge, WorkerVacancyRow } from "@/components/IconKit";
import { apiFetch } from "@/lib/api";
import { formatCurrency, formatRelativeDate, playTapFeedback } from "@/lib/formatters";

interface AppItem {
  id: string;
  job_id: string;
  worker_name: string;
  farmer_name: string;
  crop_code: string;
  crop_name_kn: string;
  crop_name_en: string;
  crop_name_hi: string;
  task_name_kn: string;
  task_name_en: string;
  task_name_hi: string;
  village: string;
  start_date: string;
  wage_amount: number;
  headcount: number;
  initiated_by: string;
  status: string;
}

interface BookingItem {
  id: string;
  job_id: string;
  status: string;
  workers_confirmed: number;
  workers_needed: number;
  farmer_name: string;
  farmer_phone: string | null;
  crop_code: string;
  crop_name_kn: string;
  crop_name_en: string;
  crop_name_hi: string;
  task_name_kn: string;
  task_name_en: string;
  task_name_hi: string;
  village: string;
  lat: number | null;
  lng: number | null;
  start_date: string;
  wage_amount: number;
  workers: Array<{
    booking_worker_id: string;
    worker_user_id: string;
    worker_name: string;
    status: string;
  }>;
}

export default function MyJobsPage() {
  const router = useRouter();
  const { lang, t, token, user, numeralScript } = useApp();
  const [apps, setApps] = useState<AppItem[]>([]);
  const [bookings, setBookings] = useState<BookingItem[]>([]);

  const loadData = useCallback(() => {
    if (!token) return;
    apiFetch<AppItem[]>("/applications/my", { token, lang }).then(setApps).catch(() => {});
    apiFetch<BookingItem[]>("/bookings", { token, lang }).then(setBookings).catch(() => {});
  }, [lang, token]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const respondApp = async (appId: string, action: "accept" | "decline") => {
    if (!token) return;
    playTapFeedback(action === "accept" ? "success" : "tap");
    await apiFetch(`/applications/${appId}/respond`, {
      method: "POST",
      token,
      lang,
      body: JSON.stringify({ action })
    });
    loadData();
  };

  const confirmApp = async (jobId: string, appId: string) => {
    if (!token) return;
    playTapFeedback("success");
    await apiFetch(`/bookings/${jobId}/confirm`, {
      method: "POST",
      token,
      lang,
      body: JSON.stringify({ application_id: appId })
    });
    loadData();
  };

  const cancelBookingWorker = async (bookingId: string) => {
    if (!token) return;
    playTapFeedback("error");
    await apiFetch(`/bookings/${bookingId}/cancel`, {
      method: "POST",
      token,
      lang,
      body: JSON.stringify({ reason: "worker_cancelled" })
    });
    router.push(`/replace/${bookingId}`);
  };

  const pickName = (kn: string, hi: string, en: string) =>
    lang === "kn" ? kn : lang === "hi" ? hi : en;

  // Simple 7-day calendar strip
  const weekDays = Array.from({ length: 7 }).map((_, idx) => {
    const d = new Date(Date.now() + idx * 86400000);
    const iso = d.toISOString().slice(0, 10);
    const hasBooking = bookings.some((b) => b.start_date === iso && b.status !== "cancelled");
    return {
      iso,
      dayNum: d.getDate(),
      weekday: d.toLocaleDateString(lang === "kn" ? "kn-IN" : lang === "hi" ? "hi-IN" : "en-IN", {
        weekday: "short"
      }),
      hasBooking
    };
  });

  const isFarmer = user?.roles?.includes("farmer");

  return (
    <AppShell
      title={t("workerHome.myJobs")}
      autoReadText={t("workerHome.myJobs")}
      backHref={isFarmer ? "/farmer" : "/worker"}
    >
      {/* 7-Day Icon Calendar Strip */}
      <div className="mb-4 grid grid-cols-7 gap-1.5">
        {weekDays.map((wd) => (
          <div
            key={wd.iso}
            className={`p-2 rounded-2xl text-center border-2 ${
              wd.hasBooking
                ? "bg-farm-greenLight border-farm-green text-farm-green font-extrabold"
                : "bg-white dark:bg-gray-900 border-gray-300"
            }`}
          >
            <div className="text-[11px]">{wd.weekday}</div>
            <div className="text-base font-extrabold">{wd.dayNum}</div>
            {wd.hasBooking && <Calendar className="w-4 h-4 mx-auto mt-0.5" />}
          </div>
        ))}
      </div>

      {/* Pending Applications & Invites */}
      {apps.filter((a) => a.status === "invited" || a.status === "accepted_by_worker").length > 0 && (
        <section className="mb-5 space-y-3">
          {apps
            .filter((a) => a.status === "invited" || a.status === "accepted_by_worker")
            .map((a) => (
              <div
                key={a.id}
                className="p-4 rounded-3xl bg-white dark:bg-gray-900 border-3 border-farm-amber border-2 space-y-3"
              >
                <div className="flex items-center justify-between gap-2">
                  <div className="flex items-center gap-3">
                    <CropIcon code={a.crop_code} className="w-10 h-10" />
                    <div>
                      <div className="font-extrabold">
                        {pickName(a.crop_name_kn, a.crop_name_hi, a.crop_name_en)} •{" "}
                        {pickName(a.task_name_kn, a.task_name_hi, a.task_name_en)}
                      </div>
                      <div className="text-sm text-gray-600 dark:text-gray-300">
                        {a.worker_name} • {a.village} • {formatCurrency(a.wage_amount, lang, numeralScript)}
                      </div>
                    </div>
                  </div>
                  <StatusBadge status={a.status} label={a.status} />
                </div>

                <div className="flex gap-2">
                  {a.status === "invited" && !isFarmer && (
                    <>
                      <button
                        type="button"
                        onClick={() => respondApp(a.id, "accept")}
                        className="flex-1 min-h-[52px] rounded-2xl bg-farm-green text-white font-extrabold flex items-center justify-center gap-1"
                      >
                        <CheckCircle2 className="w-5 h-5" />
                        {t("workerHome.accept")}
                      </button>
                      <button
                        type="button"
                        onClick={() => respondApp(a.id, "decline")}
                        className="min-w-[80px] min-h-[52px] rounded-2xl bg-farm-redLight text-farm-red font-extrabold flex items-center justify-center"
                      >
                        <XCircle className="w-5 h-5" />
                      </button>
                    </>
                  )}
                  {a.status === "accepted_by_worker" && isFarmer && (
                    <button
                      type="button"
                      onClick={() => confirmApp(a.job_id, a.id)}
                      className="flex-1 min-h-[52px] rounded-2xl bg-farm-green text-white font-extrabold flex items-center justify-center gap-2"
                    >
                      <CheckCircle2 className="w-5 h-5" />
                      {t("app.confirm")}
                    </button>
                  )}
                </div>
              </div>
            ))}
        </section>
      )}

      {/* Confirmed Bookings */}
      <section className="space-y-4">
        {bookings.map((b) => (
          <div
            key={b.id}
            className="p-4 rounded-3xl bg-white dark:bg-gray-900 border-4 border-gray-800 dark:border-gray-700 space-y-3"
          >
            <div className="flex items-start justify-between gap-2">
              <div className="flex items-center gap-3">
                <CropIcon code={b.crop_code} className="w-11 h-11" />
                <div>
                  <h2 className="text-lg font-extrabold">
                    {pickName(b.crop_name_kn, b.crop_name_hi, b.crop_name_en)} —{" "}
                    {pickName(b.task_name_kn, b.task_name_hi, b.task_name_en)}
                  </h2>
                  <p className="text-sm font-bold text-gray-600 dark:text-gray-300">
                    <MapPin className="inline w-4 h-4 mr-1 text-farm-blue" />
                    {b.village} • {formatRelativeDate(b.start_date, lang).label}
                  </p>
                </div>
              </div>
              <StatusBadge status={b.status} label={b.status} />
            </div>

            <WorkerVacancyRow filled={b.workers_confirmed} total={b.workers_needed} />

            <div className="grid grid-cols-2 sm:grid-cols-3 gap-2 pt-1">
              <Link
                href={`/attendance/${b.id}`}
                className="min-h-[52px] px-3 rounded-2xl bg-farm-blueLight text-farm-blue border-2 border-farm-blue font-extrabold text-sm flex items-center justify-center gap-1.5"
              >
                <ClipboardCheck className="w-5 h-5" />
                {t("operations.attendance")}
              </Link>

              <Link
                href={`/reviews/${b.id}`}
                className="min-h-[52px] px-3 rounded-2xl bg-farm-amberLight text-farm-amber border-2 border-farm-amber font-extrabold text-sm flex items-center justify-center gap-1.5"
              >
                <Star className="w-5 h-5" />
                {t("operations.rateGood")}
              </Link>

              <Link
                href={`/replace/${b.id}`}
                className="min-h-[52px] px-3 rounded-2xl bg-gray-100 dark:bg-gray-800 border-2 border-gray-400 font-extrabold text-sm flex items-center justify-center gap-1.5"
              >
                <RefreshCw className="w-5 h-5" />
                {t("operations.replaceTitle")}
              </Link>
            </div>

            <div className="flex items-center justify-between pt-1">
              {b.farmer_phone && (
                <a
                  href={`tel:${b.farmer_phone}`}
                  className="min-h-[48px] px-4 rounded-xl bg-farm-green text-white font-bold text-sm inline-flex items-center gap-1.5"
                >
                  <Phone className="w-4 h-4" />
                  {t("workerHome.callFarmer")}
                </a>
              )}
              {b.status === "confirmed" && (
                <button
                  type="button"
                  onClick={() => cancelBookingWorker(b.id)}
                  className="min-h-[48px] px-4 rounded-xl bg-farm-redLight text-farm-red font-bold text-sm"
                >
                  {t("app.cancel")}
                </button>
              )}
            </div>
          </div>
        ))}
      </section>
    </AppShell>
  );
}
