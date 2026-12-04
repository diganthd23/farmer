"use client";

import React, { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { CheckCircle2, MapPin, Tractor, User } from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { useApp } from "@/components/AppProvider";
import { EquipmentIcon, TaskIcon } from "@/components/IconKit";
import { apiFetch } from "@/lib/api";
import { formatCurrency, formatDistance, playTapFeedback } from "@/lib/formatters";

interface CatalogItem {
  code: string;
  name: string;
  icon_key: string;
}

interface LocationItem {
  id: string;
  village: string;
  name: string;
}

export default function ProfileWizardPage() {
  const router = useRouter();
  const { lang, t, token, user, numeralScript } = useApp();
  const [step, setStep] = useState(0);

  const [locations, setLocations] = useState<LocationItem[]>([]);
  const [skillsCatalog, setSkillsCatalog] = useState<CatalogItem[]>([]);
  const [equipCatalog, setEquipCatalog] = useState<CatalogItem[]>([]);

  const [fullName, setFullName] = useState(user?.full_name || "");
  const [locationId, setLocationId] = useState("");
  const [selectedSkills, setSelectedSkills] = useState<string[]>(["transplanting"]);
  const [expYears, setExpYears] = useState(2);
  const [wageMin, setWageMin] = useState(600);
  const [radiusKm, setRadiusKm] = useState(15);
  const [operateEquip, setOperateEquip] = useState<string[]>([]);
  const [ownEquip, setOwnEquip] = useState<string[]>([]);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    Promise.all([
      apiFetch<LocationItem[]>(`/catalog/locations?lang=${lang}`, { lang }),
      apiFetch<CatalogItem[]>(`/catalog/skills?lang=${lang}`, { lang }),
      apiFetch<CatalogItem[]>(`/catalog/equipment?lang=${lang}`, { lang })
    ])
      .then(([locs, sks, eqs]) => {
        setLocations(locs);
        if (locs[0] && !locationId) setLocationId(locs[0].id);
        setSkillsCatalog(sks);
        setEquipCatalog(eqs);
      })
      .catch(() => {});
  }, [lang, locationId]);

  const toggleItem = (list: string[], setter: (v: string[]) => void, code: string) => {
    playTapFeedback("tap");
    setter(list.includes(code) ? list.filter((c) => c !== code) : [...list, code]);
  };

  const saveProfile = async () => {
    if (!token) {
      router.push("/auth?role=worker");
      return;
    }
    setSaving(true);
    try {
      await apiFetch("/workers/me", {
        method: "PUT",
        token,
        lang,
        body: JSON.stringify({
          full_name: fullName || "Worker",
          location_id: locationId || undefined,
          max_travel_km: radiusKm,
          preferred_wage_min: wageMin,
          preferred_wage_max: wageMin + 250,
          years_experience_total: expYears,
          skills: selectedSkills.map((s) => ({ skill_code: s, years_experience: expYears })),
          equipment_abilities: operateEquip.map((eq) => ({
            equipment_code: eq,
            can_operate: true,
            license_type: eq === "tractor" ? "LMV-TRACTOR" : null,
            years_operating: expYears
          })),
          availability: [{ weekly_days: [0, 1, 2, 3, 4, 5, 6], is_available: true }]
        })
      });
      if (ownEquip.length > 0) {
        await apiFetch("/equipment/my", {
          method: "PUT",
          token,
          lang,
          body: JSON.stringify(
            ownEquip.map((eq) => ({
              equipment_code: eq,
              owns_or_has_access: true,
              is_available_for_rent: true,
              with_operator: operateEquip.includes(eq),
              daily_rent_inr: eq === "tractor" ? 1200 : 500
            }))
          )
        });
      }
      playTapFeedback("success");
      router.push("/worker");
    } finally {
      setSaving(false);
    }
  };

  const totalSteps = 4;

  return (
    <AppShell
      title={t("profileWizard.title")}
      autoReadText={
        step === 0
          ? t("profileWizard.villageLabel")
          : step === 1
          ? t("profileWizard.skillsLabel")
          : step === 2
          ? t("profileWizard.wageLabel")
          : t("profileWizard.equipAbilityLabel")
      }
      backHref="/worker"
      onVoiceTranscript={(res) => {
        if (step === 0 && res.transcript) setFullName(res.transcript);
      }}
    >
      {/* Dot Progress Bar */}
      <div className="flex items-center justify-center gap-3 mb-5">
        {Array.from({ length: totalSteps }).map((_, idx) => (
          <div
            key={idx}
            className={`h-4 rounded-full transition-all ${
              idx === step
                ? "w-10 bg-farm-green"
                : idx < step
                ? "w-4 bg-farm-green"
                : "w-4 bg-gray-300"
            }`}
          />
        ))}
      </div>

      {step === 0 && (
        <div className="space-y-4">
          <label className="block font-extrabold text-lg">
            <User className="inline w-6 h-6 mr-2 text-farm-green" />
            {t("profileWizard.nameLabel")}
          </label>
          <input
            type="text"
            value={fullName}
            onChange={(e) => setFullName(e.target.value)}
            placeholder="Ramesh"
            className="w-full min-h-[56px] px-4 rounded-2xl border-2 border-gray-400 bg-white dark:bg-gray-900 text-xl font-bold"
          />

          <label className="block font-extrabold text-lg pt-2">
            <MapPin className="inline w-6 h-6 mr-2 text-farm-green" />
            {t("profileWizard.villageLabel")}
          </label>
          <div className="grid grid-cols-2 gap-3">
            {locations.slice(0, 8).map((loc) => (
              <button
                key={loc.id}
                type="button"
                onClick={() => {
                  playTapFeedback("tap");
                  setLocationId(loc.id);
                }}
                className={`min-h-[64px] p-3 rounded-2xl border-2 font-bold text-base ${
                  locationId === loc.id
                    ? "bg-farm-green text-white border-farm-green"
                    : "bg-white dark:bg-gray-900 border-gray-300"
                }`}
              >
                {loc.name}
              </button>
            ))}
          </div>
        </div>
      )}

      {step === 1 && (
        <div className="space-y-4">
          <h2 className="text-xl font-extrabold">{t("profileWizard.skillsLabel")}</h2>
          <div className="grid grid-cols-2 sm:grid-cols-3 gap-3">
            {skillsCatalog.slice(0, 9).map((s) => {
              const active = selectedSkills.includes(s.code);
              return (
                <button
                  key={s.code}
                  type="button"
                  onClick={() => toggleItem(selectedSkills, setSelectedSkills, s.code)}
                  className={`min-h-[84px] p-3 rounded-2xl border-3 flex flex-col items-center justify-center gap-1.5 font-bold ${
                    active
                      ? "bg-farm-greenLight border-farm-green text-farm-green border-4"
                      : "bg-white dark:bg-gray-900 border-2 border-gray-300"
                  }`}
                >
                  <TaskIcon code={s.icon_key} className="w-8 h-8" />
                  <span className="text-sm text-center">{s.name}</span>
                </button>
              );
            })}
          </div>
        </div>
      )}

      {step === 2 && (
        <div className="space-y-6">
          <div>
            <h2 className="text-xl font-extrabold mb-3">{t("profileWizard.experienceLabel")}</h2>
            <div className="grid grid-cols-4 gap-2">
              {[1, 2, 5, 10].map((y) => (
                <button
                  key={y}
                  type="button"
                  onClick={() => {
                    playTapFeedback("tap");
                    setExpYears(y);
                  }}
                  className={`min-h-[64px] rounded-2xl border-2 text-xl font-extrabold ${
                    expYears === y
                      ? "bg-farm-green text-white border-farm-green"
                      : "bg-white dark:bg-gray-900 border-gray-300"
                  }`}
                >
                  {y}+
                </button>
              ))}
            </div>
          </div>

          <div>
            <h2 className="text-xl font-extrabold mb-3">{t("profileWizard.wageLabel")}</h2>
            <div className="grid grid-cols-2 gap-3">
              {[500, 600, 750, 900].map((w) => (
                <button
                  key={w}
                  type="button"
                  onClick={() => {
                    playTapFeedback("tap");
                    setWageMin(w);
                  }}
                  className={`min-h-[64px] rounded-2xl border-2 text-xl font-extrabold ${
                    wageMin === w
                      ? "bg-farm-green text-white border-farm-green"
                      : "bg-white dark:bg-gray-900 border-gray-300"
                  }`}
                >
                  {formatCurrency(w, lang, numeralScript)}
                </button>
              ))}
            </div>
          </div>

          <div>
            <h2 className="text-xl font-extrabold mb-3">{t("profileWizard.radiusLabel")}</h2>
            <div className="grid grid-cols-3 gap-3">
              {[10, 20, 35].map((km) => (
                <button
                  key={km}
                  type="button"
                  onClick={() => {
                    playTapFeedback("tap");
                    setRadiusKm(km);
                  }}
                  className={`min-h-[64px] rounded-2xl border-2 text-lg font-extrabold ${
                    radiusKm === km
                      ? "bg-farm-green text-white border-farm-green"
                      : "bg-white dark:bg-gray-900 border-gray-300"
                  }`}
                >
                  {formatDistance(km, lang, numeralScript)}
                </button>
              ))}
            </div>
          </div>
        </div>
      )}

      {step === 3 && (
        <div className="space-y-6">
          <div>
            <h2 className="text-xl font-extrabold mb-2 flex items-center gap-2">
              <Tractor className="w-6 h-6 text-farm-green" />
              {t("profileWizard.equipAbilityLabel")}
            </h2>
            <div className="grid grid-cols-2 gap-3">
              {equipCatalog.map((eq) => {
                const active = operateEquip.includes(eq.code);
                return (
                  <button
                    key={eq.code}
                    type="button"
                    onClick={() => toggleItem(operateEquip, setOperateEquip, eq.code)}
                    className={`min-h-[72px] p-3 rounded-2xl flex items-center gap-3 font-bold ${
                      active
                        ? "bg-farm-greenLight border-4 border-farm-green text-farm-green"
                        : "bg-white dark:bg-gray-900 border-2 border-gray-300"
                    }`}
                  >
                    <EquipmentIcon code={eq.icon_key} className="w-7 h-7 shrink-0" />
                    <span className="text-sm text-left">{eq.name}</span>
                  </button>
                );
              })}
            </div>
          </div>

          <div>
            <h2 className="text-xl font-extrabold mb-2">{t("profileWizard.equipOwnLabel")}</h2>
            <div className="grid grid-cols-2 gap-3">
              {equipCatalog.map((eq) => {
                const active = ownEquip.includes(eq.code);
                return (
                  <button
                    key={eq.code}
                    type="button"
                    onClick={() => toggleItem(ownEquip, setOwnEquip, eq.code)}
                    className={`min-h-[72px] p-3 rounded-2xl flex items-center gap-3 font-bold ${
                      active
                        ? "bg-farm-blueLight border-4 border-farm-blue text-farm-blue"
                        : "bg-white dark:bg-gray-900 border-2 border-gray-300"
                    }`}
                  >
                    <EquipmentIcon code={eq.icon_key} className="w-7 h-7 shrink-0" />
                    <span className="text-sm text-left">{eq.name}</span>
                  </button>
                );
              })}
            </div>
          </div>
        </div>
      )}

      {/* Giant Back / Next Controls */}
      <div className="mt-8 flex gap-3">
        {step > 0 && (
          <button
            type="button"
            onClick={() => {
              playTapFeedback("tap");
              setStep((s) => s - 1);
            }}
            className="flex-1 min-h-[64px] rounded-2xl bg-gray-200 dark:bg-gray-800 font-extrabold text-xl"
          >
            {t("app.back")}
          </button>
        )}
        {step < totalSteps - 1 ? (
          <button
            type="button"
            onClick={() => {
              playTapFeedback("tap");
              setStep((s) => s + 1);
            }}
            className="flex-1 min-h-[64px] rounded-2xl bg-farm-green text-white font-extrabold text-xl"
          >
            {t("app.next")}
          </button>
        ) : (
          <button
            type="button"
            disabled={saving}
            onClick={saveProfile}
            className="flex-1 min-h-[64px] rounded-2xl bg-farm-green text-white font-extrabold text-xl flex items-center justify-center gap-2"
          >
            <CheckCircle2 className="w-7 h-7" />
            {t("profileWizard.saveDone")}
          </button>
        )}
      </div>
    </AppShell>
  );
}
