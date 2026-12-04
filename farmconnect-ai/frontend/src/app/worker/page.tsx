"use client";

import React from "react";
import Link from "next/link";
import { Banknote, ClipboardList, Search, User } from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { useApp } from "@/components/AppProvider";
import { playTapFeedback } from "@/lib/formatters";

export default function WorkerHomePage() {
  const { t } = useApp();

  const tiles = [
    {
      href: "/worker/find",
      label: t("workerHome.findWork"),
      icon: Search,
      style: "border-farm-green bg-farm-greenLight text-farm-green"
    },
    {
      href: "/jobs",
      label: t("workerHome.myJobs"),
      icon: ClipboardList,
      style: "border-farm-blue bg-farm-blueLight text-farm-blue"
    },
    {
      href: "/wages",
      label: t("workerHome.myMoney"),
      icon: Banknote,
      style: "border-farm-amber bg-farm-amberLight text-farm-amber"
    },
    {
      href: "/profile",
      label: t("workerHome.myProfile"),
      icon: User,
      style: "border-gray-700 bg-white dark:bg-gray-900 text-gray-900 dark:text-white"
    }
  ];

  return (
    <AppShell
      title={t("workerHome.title")}
      autoReadText={t("workerHome.autoReadPrompt")}
      backHref="/role"
    >
      <div className="grid grid-cols-2 gap-4 py-2">
        {tiles.map((tile) => {
          const Icon = tile.icon;
          return (
            <Link
              key={tile.href}
              href={tile.href}
              onClick={() => playTapFeedback("tap")}
              className={`min-h-[168px] p-4 rounded-3xl border-4 shadow-md flex flex-col items-center justify-center gap-3 text-center active:scale-95 transition-transform ${tile.style}`}
            >
              <Icon className="w-14 h-14 shrink-0" />
              <span className="text-xl font-extrabold leading-tight">{tile.label}</span>
            </Link>
          );
        })}
      </div>
    </AppShell>
  );
}
