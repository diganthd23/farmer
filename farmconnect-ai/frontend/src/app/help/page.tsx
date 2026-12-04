"use client";

import React from "react";
import { CheckCircle2, Mic, Volume2 } from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { useApp } from "@/components/AppProvider";

export default function HelpPage() {
  const { t } = useApp();

  const cards = [
    {
      icon: Mic,
      color: "bg-farm-greenLight text-farm-green border-farm-green",
      text: t("helpPage.step1"),
      anim: "animate-bounce"
    },
    {
      icon: CheckCircle2,
      color: "bg-farm-amberLight text-farm-amber border-farm-amber",
      text: t("helpPage.step2"),
      anim: "animate-pulse"
    },
    {
      icon: Volume2,
      color: "bg-farm-blueLight text-farm-blue border-farm-blue",
      text: t("helpPage.step3"),
      anim: ""
    }
  ];

  const fullReadout = `${t("helpPage.step1")}. ${t("helpPage.step2")}. ${t("helpPage.step3")}.`;

  return (
    <AppShell title={t("helpPage.title")} autoReadText={fullReadout} backHref="/role">
      <div className="space-y-4 max-w-md mx-auto">
        {cards.map((c, idx) => {
          const Icon = c.icon;
          return (
            <div
              key={idx}
              className={`p-5 rounded-3xl border-4 flex items-center gap-4 ${c.color}`}
            >
              <div className={`w-16 h-16 rounded-2xl bg-white flex items-center justify-center shrink-0 ${c.anim}`}>
                <Icon className="w-10 h-10" />
              </div>
              <p className="text-lg font-extrabold">{c.text}</p>
            </div>
          );
        })}
      </div>
    </AppShell>
  );
}
