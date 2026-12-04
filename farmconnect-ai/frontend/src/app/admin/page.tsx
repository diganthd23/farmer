"use client";

import React, { useCallback, useEffect, useState } from "react";
import { Activity, CheckCircle2, Shield, TrendingUp, Users } from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { AuthUser, useApp } from "@/components/AppProvider";
import { apiFetch } from "@/lib/api";

interface AdminMetrics {
  is_simulated: boolean;
  kpis: {
    total_users: number;
    total_jobs: number;
    open_jobs: number;
    confirmed_bookings: number;
    fill_rate: number;
    attendance_rate: number;
    cancellation_rate: number;
    avg_match_time_ms: number;
    wage_records_total: number;
    wage_records_paid: number;
    open_disputes: number;
  };
  seasonal_demand: Array<{
    task_code: string;
    task_name_en: string;
    task_name_kn: string;
    months: Record<string, number>;
  }>;
  disputes: Array<{
    id: string;
    category: string;
    description_text: string | null;
    status: string;
  }>;
  recent_events: Array<{
    id: string;
    entity_type: string;
    action: string;
    created_at: string;
  }>;
}

export default function AdminDashboardPage() {
  const { lang, setLang, t, token, user, setAuth } = useApp();
  const [metrics, setMetrics] = useState<AdminMetrics | null>(null);
  const [err, setErr] = useState<string | null>(null);

  const isAdmin = user?.roles?.includes("admin");

  const loadMetrics = useCallback(() => {
    if (!token || !isAdmin) return;
    apiFetch<AdminMetrics>("/admin/metrics", { token, lang })
      .then((m) => {
        setMetrics(m);
        setErr(null);
      })
      .catch((e) => setErr(e.message));
  }, [isAdmin, lang, token]);

  useEffect(() => {
    loadMetrics();
  }, [loadMetrics]);

  const demoAdminLogin = async () => {
    await apiFetch("/auth/request-otp", {
      method: "POST",
      body: JSON.stringify({ phone: "9999999999" })
    });
    const res = await apiFetch<{
      access_token: string;
      refresh_token: string;
      user: AuthUser;
    }>("/auth/verify-otp", {
      method: "POST",
      body: JSON.stringify({ phone: "9999999999", otp: "1234", roles: ["admin"] })
    });
    setAuth(res.access_token, res.refresh_token, res.user);
  };

  const resolveDispute = async (id: string) => {
    if (!token) return;
    await apiFetch(`/admin/disputes/${id}`, {
      method: "PATCH",
      token,
      body: JSON.stringify({ status: "resolved", admin_resolution: "Resolved by admin" })
    });
    loadMetrics();
  };

  return (
    <AppShell title={t("admin.title")} backHref="/role" showDemoBadge>
      <div className="mb-4 flex items-center justify-between gap-2">
        <div className="flex gap-2">
          <button
            type="button"
            onClick={() => setLang("en")}
            className={`min-h-[48px] px-4 rounded-xl border-2 font-bold ${
              lang === "en" ? "bg-farm-green text-white border-farm-green" : "bg-white border-gray-300"
            }`}
          >
            English
          </button>
          <button
            type="button"
            onClick={() => setLang("kn")}
            className={`min-h-[48px] px-4 rounded-xl border-2 font-bold ${
              lang === "kn" ? "bg-farm-green text-white border-farm-green" : "bg-white border-gray-300"
            }`}
          >
            ಕನ್ನಡ
          </button>
        </div>

        {!isAdmin && (
          <button
            type="button"
            onClick={demoAdminLogin}
            className="min-h-[48px] px-4 rounded-xl bg-farm-blue text-white font-extrabold flex items-center gap-2"
          >
            <Shield className="w-5 h-5" />
            Demo Admin Sign In
          </button>
        )}
      </div>

      {err && (
        <div className="mb-4 p-3 rounded-2xl bg-farm-redLight text-farm-red font-bold">{err}</div>
      )}

      {metrics && (
        <div className="space-y-6">
          {/* KPI Grid */}
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
            <div className="p-4 rounded-2xl bg-white dark:bg-gray-900 border-2 border-gray-300">
              <div className="text-xs font-bold text-gray-500">{t("admin.fillRate")}</div>
              <div className="text-2xl font-extrabold text-farm-green">
                {Math.round(metrics.kpis.fill_rate * 100)}%
              </div>
            </div>
            <div className="p-4 rounded-2xl bg-white dark:bg-gray-900 border-2 border-gray-300">
              <div className="text-xs font-bold text-gray-500">{t("admin.attendanceRate")}</div>
              <div className="text-2xl font-extrabold text-farm-blue">
                {Math.round(metrics.kpis.attendance_rate * 100)}%
              </div>
            </div>
            <div className="p-4 rounded-2xl bg-white dark:bg-gray-900 border-2 border-gray-300">
              <div className="text-xs font-bold text-gray-500">{t("admin.cancelRate")}</div>
              <div className="text-2xl font-extrabold text-farm-amber">
                {Math.round(metrics.kpis.cancellation_rate * 100)}%
              </div>
            </div>
            <div className="p-4 rounded-2xl bg-white dark:bg-gray-900 border-2 border-gray-300">
              <div className="text-xs font-bold text-gray-500">{t("admin.avgMatchTime")}</div>
              <div className="text-2xl font-extrabold">
                {metrics.kpis.avg_match_time_ms} ms
              </div>
            </div>
          </div>

          <div className="grid grid-cols-3 gap-3 text-center">
            <div className="p-3 rounded-2xl bg-farm-greenLight font-extrabold">
              <Users className="w-5 h-5 mx-auto mb-1 text-farm-green" />
              {metrics.kpis.total_users} Users
            </div>
            <div className="p-3 rounded-2xl bg-farm-blueLight font-extrabold">
              <TrendingUp className="w-5 h-5 mx-auto mb-1 text-farm-blue" />
              {metrics.kpis.total_jobs} Jobs
            </div>
            <div className="p-3 rounded-2xl bg-farm-amberLight font-extrabold">
              <Activity className="w-5 h-5 mx-auto mb-1 text-farm-amber" />
              {metrics.kpis.open_disputes} Disputes
            </div>
          </div>

          {/* Seasonal Demand Heat Matrix */}
          <div className="p-4 rounded-3xl bg-white dark:bg-gray-900 border-2 border-gray-300 overflow-x-auto">
            <h2 className="text-lg font-extrabold mb-3">{t("admin.demandChart")}</h2>
            <table className="w-full text-sm text-left">
              <thead>
                <tr className="border-b-2 border-gray-200">
                  <th className="py-2 pr-3">Task</th>
                  {Array.from({ length: 12 }).map((_, i) => (
                    <th key={i} className="px-1.5 text-center">
                      M{i + 1}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {metrics.seasonal_demand.map((row) => (
                  <tr key={row.task_code} className="border-b border-gray-100">
                    <td className="py-2 pr-3 font-bold">
                      {lang === "kn" ? row.task_name_kn : row.task_name_en}
                    </td>
                    {Array.from({ length: 12 }).map((_, i) => {
                      const val = row.months[String(i + 1)] || 0;
                      return (
                        <td key={i} className="px-1 py-1 text-center">
                          <span
                            className={`inline-block min-w-[26px] rounded px-1 font-bold ${
                              val >= 10
                                ? "bg-farm-green text-white"
                                : val > 0
                                ? "bg-farm-greenLight text-farm-green"
                                : "text-gray-300"
                            }`}
                          >
                            {val || "·"}
                          </span>
                        </td>
                      );
                    })}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          {/* Disputes */}
          <div className="p-4 rounded-3xl bg-white dark:bg-gray-900 border-2 border-gray-300 space-y-2">
            <h2 className="text-lg font-extrabold">{t("admin.disputes")}</h2>
            {metrics.disputes.length === 0 ? (
              <p className="text-sm text-gray-500">0</p>
            ) : (
              metrics.disputes.map((d) => (
                <div
                  key={d.id}
                  className="p-3 rounded-2xl bg-gray-50 dark:bg-gray-800 flex items-center justify-between gap-2"
                >
                  <div>
                    <div className="font-bold">{d.category}</div>
                    <div className="text-xs text-gray-500">{d.description_text}</div>
                  </div>
                  {d.status !== "resolved" ? (
                    <button
                      type="button"
                      onClick={() => resolveDispute(d.id)}
                      className="min-h-[48px] px-3 rounded-xl bg-farm-green text-white font-bold text-sm flex items-center gap-1"
                    >
                      <CheckCircle2 className="w-4 h-4" />
                      Resolve
                    </button>
                  ) : (
                    <span className="text-xs font-bold text-farm-green">Resolved</span>
                  )}
                </div>
              ))
            )}
          </div>

          {/* Recent Events */}
          <div className="p-4 rounded-3xl bg-white dark:bg-gray-900 border-2 border-gray-300 space-y-1">
            <h2 className="text-lg font-extrabold mb-2">{t("admin.events")}</h2>
            {metrics.recent_events.slice(0, 8).map((ev) => (
              <div key={ev.id} className="text-xs flex justify-between py-1 border-b border-gray-100">
                <span className="font-bold">
                  {ev.entity_type} • {ev.action}
                </span>
                <span className="text-gray-500">{ev.created_at.slice(0, 19)}</span>
              </div>
            ))}
          </div>
        </div>
      )}
    </AppShell>
  );
}
