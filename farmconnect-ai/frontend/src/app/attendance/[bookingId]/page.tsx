"use client";

import React, { useEffect, useState } from "react";
import { useParams, useRouter } from "next/navigation";
import { AlertTriangle, CheckCircle2, User, XCircle } from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { useApp } from "@/components/AppProvider";
import { apiFetch } from "@/lib/api";
import { playTapFeedback } from "@/lib/formatters";

interface BookingWorkerItem {
  booking_worker_id: string;
  worker_user_id: string;
  worker_name: string;
  status: string;
}

export default function AttendancePage() {
  const { bookingId } = useParams<{ bookingId: string }>();
  const router = useRouter();
  const { lang, t, token } = useApp();
  const [workers, setWorkers] = useState<BookingWorkerItem[]>([]);
  const [statuses, setStatuses] = useState<Record<string, "present" | "absent" | "disputed">>({});
  const [workDate, setWorkDate] = useState(new Date().toISOString().slice(0, 10));
  const [savedOk, setSavedOk] = useState(false);

  useEffect(() => {
    if (!token) return;
    apiFetch<Array<{ id: string; start_date: string; workers: BookingWorkerItem[] }>>("/bookings", {
      token,
      lang
    })
      .then((bks) => {
        const bk = bks.find((b) => b.id === bookingId);
        if (!bk) return;
        setWorkDate(bk.start_date);
        setWorkers(bk.workers);
        const init: Record<string, "present" | "absent" | "disputed"> = {};
        bk.workers.forEach((w) => {
          init[w.booking_worker_id] = "present";
        });
        setStatuses(init);
      })
      .catch(() => {});
  }, [bookingId, lang, token]);

  const saveAttendance = async () => {
    if (!token) return;
    playTapFeedback("success");
    await apiFetch("/attendance/mark", {
      method: "POST",
      token,
      lang,
      body: JSON.stringify({
        booking_id: bookingId,
        work_date: workDate,
        entries: workers.map((w) => ({
          booking_worker_id: w.booking_worker_id,
          status: statuses[w.booking_worker_id] || "present"
        }))
      })
    });
    setSavedOk(true);
    setTimeout(() => router.push("/wages"), 700);
  };

  return (
    <AppShell title={t("operations.attendance")} autoReadText={t("operations.attendance")} backHref="/jobs">
      {savedOk && (
        <div className="mb-4 p-3 rounded-2xl bg-farm-greenLight border-2 border-farm-green text-farm-green font-extrabold text-center">
          ✓ {t("operations.attendance")}
        </div>
      )}

      <div className="mb-4">
        <input
          type="date"
          value={workDate}
          onChange={(e) => setWorkDate(e.target.value)}
          className="w-full min-h-[52px] px-4 rounded-2xl border-2 border-gray-300 bg-white dark:bg-gray-900 font-bold"
        />
      </div>

      <div className="space-y-3">
        {workers.map((w) => {
          const st = statuses[w.booking_worker_id] || "present";
          return (
            <div
              key={w.booking_worker_id}
              className="p-4 rounded-3xl bg-white dark:bg-gray-900 border-2 border-gray-300 space-y-3"
            >
              <div className="flex items-center gap-3 font-extrabold text-lg">
                <div className="w-12 h-12 rounded-full bg-farm-blueLight text-farm-blue flex items-center justify-center">
                  <User className="w-7 h-7" />
                </div>
                <span>{w.worker_name}</span>
              </div>

              <div className="grid grid-cols-3 gap-2">
                <button
                  type="button"
                  onClick={() => {
                    playTapFeedback("tap");
                    setStatuses((p) => ({ ...p, [w.booking_worker_id]: "present" }));
                  }}
                  className={`min-h-[60px] rounded-2xl font-extrabold flex flex-col items-center justify-center gap-1 border-2 ${
                    st === "present"
                      ? "bg-farm-green text-white border-farm-green"
                      : "bg-gray-50 dark:bg-gray-800 border-gray-300"
                  }`}
                >
                  <CheckCircle2 className="w-6 h-6" />
                  <span className="text-xs">{t("operations.present")}</span>
                </button>

                <button
                  type="button"
                  onClick={() => {
                    playTapFeedback("tap");
                    setStatuses((p) => ({ ...p, [w.booking_worker_id]: "absent" }));
                  }}
                  className={`min-h-[60px] rounded-2xl font-extrabold flex flex-col items-center justify-center gap-1 border-2 ${
                    st === "absent"
                      ? "bg-farm-red text-white border-farm-red"
                      : "bg-gray-50 dark:bg-gray-800 border-gray-300"
                  }`}
                >
                  <XCircle className="w-6 h-6" />
                  <span className="text-xs">{t("operations.absent")}</span>
                </button>

                <button
                  type="button"
                  onClick={() => {
                    playTapFeedback("tap");
                    setStatuses((p) => ({ ...p, [w.booking_worker_id]: "disputed" }));
                  }}
                  className={`min-h-[60px] rounded-2xl font-extrabold flex flex-col items-center justify-center gap-1 border-2 ${
                    st === "disputed"
                      ? "bg-farm-amber text-white border-farm-amber"
                      : "bg-gray-50 dark:bg-gray-800 border-gray-300"
                  }`}
                >
                  <AlertTriangle className="w-6 h-6" />
                  <span className="text-xs">{t("operations.dispute")}</span>
                </button>
              </div>
            </div>
          );
        })}
      </div>

      {workers.length > 0 && (
        <button
          type="button"
          onClick={saveAttendance}
          className="mt-6 w-full min-h-[64px] rounded-2xl bg-farm-green text-white font-extrabold text-xl shadow-lg"
        >
          {t("operations.markAll")}
        </button>
      )}
    </AppShell>
  );
}
