"use client";

import React from "react";
import { useRouter } from "next/navigation";
import { HardHat, Shield, Sprout, Tractor } from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { useApp } from "@/components/AppProvider";
import { playTapFeedback } from "@/lib/formatters";

export default function RolePickerPage() {
  const router = useRouter();
  const { t, lowLiteracy } = useApp();

  const selectRole = (role: "worker" | "farmer" | "provider") => {
    playTapFeedback("success");
    localStorage.setItem("fc_selected_role", role);
    router.push(`/auth?role=${role}`);
  };

  return (
    <AppShell
      title={t("rolePicker.title")}
      autoReadText={t("rolePicker.autoReadPrompt")}
      backHref="/"
    >
      <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 py-2">
        <button
          type="button"
          onClick={() => selectRole("worker")}
          className="min-h-[150px] p-6 rounded-3xl bg-white dark:bg-gray-900 border-4 border-farm-green shadow-md flex flex-col items-center justify-center gap-3 active:scale-95 transition-transform"
        >
          <div className="w-20 h-20 rounded-2xl bg-farm-greenLight text-farm-green flex items-center justify-center">
            <HardHat className="w-12 h-12" />
          </div>
          <span className="text-2xl font-extrabold">{t("rolePicker.worker")}</span>
          {!lowLiteracy && (
            <span className="text-sm text-sunlight-muted dark:text-gray-300">
              {t("rolePicker.workerSub")}
            </span>
          )}
        </button>

        <button
          type="button"
          onClick={() => selectRole("farmer")}
          className="min-h-[150px] p-6 rounded-3xl bg-white dark:bg-gray-900 border-4 border-farm-amber shadow-md flex flex-col items-center justify-center gap-3 active:scale-95 transition-transform"
        >
          <div className="w-20 h-20 rounded-2xl bg-farm-amberLight text-farm-amber flex items-center justify-center">
            <Sprout className="w-12 h-12" />
          </div>
          <span className="text-2xl font-extrabold">{t("rolePicker.farmer")}</span>
          {!lowLiteracy && (
            <span className="text-sm text-sunlight-muted dark:text-gray-300">
              {t("rolePicker.farmerSub")}
            </span>
          )}
        </button>

        <button
          type="button"
          onClick={() => selectRole("provider")}
          className="sm:col-span-2 min-h-[120px] p-5 rounded-3xl bg-white dark:bg-gray-900 border-4 border-farm-blue shadow-md flex items-center justify-center gap-5 active:scale-95 transition-transform"
        >
          <div className="w-16 h-16 rounded-2xl bg-farm-blueLight text-farm-blue flex items-center justify-center shrink-0">
            <Tractor className="w-10 h-10" />
          </div>
          <div className="text-left">
            <div className="text-2xl font-extrabold">{t("rolePicker.provider")}</div>
            {!lowLiteracy && (
              <div className="text-sm text-sunlight-muted dark:text-gray-300">
                {t("rolePicker.providerSub")}
              </div>
            )}
          </div>
        </button>
      </div>

      <div className="mt-6 flex justify-center">
        <button
          type="button"
          onClick={() => {
            playTapFeedback("tap");
            router.push("/admin");
          }}
          className="min-h-[48px] px-4 py-2 rounded-xl border-2 border-gray-300 text-sm font-bold inline-flex items-center gap-2 text-gray-700 dark:text-gray-300"
        >
          <Shield className="w-4 h-4" />
          {t("rolePicker.admin")}
        </button>
      </div>
    </AppShell>
  );
}
