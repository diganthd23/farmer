"use client";

import React from "react";
import {
  AlertTriangle,
  Award,
  Banknote,
  Calendar,
  CheckCircle2,
  Clock,
  CloudRain,
  Droplets,
  HelpCircle,
  MapPin,
  Phone,
  ShieldCheck,
  Sparkles,
  Sun,
  Tractor,
  User,
  Users,
  Wrench,
  XCircle
} from "lucide-react";

export function CropIcon({ code, className = "w-10 h-10" }: { code: string; className?: string }) {
  switch (code) {
    case "arecanut":
      return (
        <svg viewBox="0 0 48 48" className={className} aria-hidden="true">
          <path d="M24 44V16" stroke="#78350F" strokeWidth="4" strokeLinecap="round" />
          <path d="M24 16C16 10 10 14 8 18" stroke="#15803D" strokeWidth="3.5" fill="none" strokeLinecap="round" />
          <path d="M24 16C32 10 38 14 40 18" stroke="#15803D" strokeWidth="3.5" fill="none" strokeLinecap="round" />
          <path d="M24 14C20 6 16 6 14 8" stroke="#16A34A" strokeWidth="3" fill="none" strokeLinecap="round" />
          <path d="M24 14C28 6 32 6 34 8" stroke="#16A34A" strokeWidth="3" fill="none" strokeLinecap="round" />
          <circle cx="20" cy="21" r="3" fill="#D97706" />
          <circle cx="28" cy="21" r="3" fill="#D97706" />
          <circle cx="24" cy="24" r="3" fill="#B45309" />
        </svg>
      );
    case "coconut":
      return (
        <svg viewBox="0 0 48 48" className={className} aria-hidden="true">
          <circle cx="24" cy="28" r="11" fill="#78350F" />
          <circle cx="20" cy="25" r="2" fill="#FDE68A" />
          <circle cx="26" cy="25" r="2" fill="#FDE68A" />
          <path d="M24 17C16 9 10 12 8 16" stroke="#15803D" strokeWidth="3.5" fill="none" strokeLinecap="round" />
          <path d="M24 17C32 9 38 12 40 16" stroke="#15803D" strokeWidth="3.5" fill="none" strokeLinecap="round" />
        </svg>
      );
    case "paddy":
      return (
        <svg viewBox="0 0 48 48" className={className} aria-hidden="true">
          <path d="M16 42C16 28 20 18 28 10" stroke="#CA8A04" strokeWidth="3.5" fill="none" strokeLinecap="round" />
          <path d="M24 42C24 28 28 20 36 12" stroke="#16A34A" strokeWidth="3" fill="none" strokeLinecap="round" />
          <ellipse cx="26" cy="14" rx="3" ry="5" transform="rotate(-30 26 14)" fill="#EAB308" />
          <ellipse cx="21" cy="20" rx="3" ry="5" transform="rotate(-30 21 20)" fill="#EAB308" />
          <ellipse cx="33" cy="16" rx="2.5" ry="4.5" transform="rotate(-25 33 16)" fill="#FACC15" />
        </svg>
      );
    case "rubber":
      return (
        <svg viewBox="0 0 48 48" className={className} aria-hidden="true">
          <rect x="17" y="6" width="14" height="36" rx="4" fill="#78350F" />
          <path d="M18 18L30 26" stroke="#FDE68A" strokeWidth="2.5" strokeLinecap="round" />
          <path d="M26 29H36L34 38H28Z" fill="#E5E7EB" stroke="#374151" strokeWidth="2" />
          <circle cx="31" cy="27" r="2" fill="#FEF3C7" />
        </svg>
      );
    case "pepper":
      return (
        <svg viewBox="0 0 48 48" className={className} aria-hidden="true">
          <path d="M24 8V40" stroke="#15803D" strokeWidth="3" strokeLinecap="round" />
          <circle cx="18" cy="16" r="4" fill="#1F2937" />
          <circle cx="30" cy="20" r="4" fill="#DC2626" />
          <circle cx="18" cy="26" r="4" fill="#15803D" />
          <circle cx="30" cy="31" r="4" fill="#1F2937" />
        </svg>
      );
    case "banana":
      return (
        <svg viewBox="0 0 48 48" className={className} aria-hidden="true">
          <path d="M12 32C18 38 32 36 36 16" stroke="#EAB308" strokeWidth="7" fill="none" strokeLinecap="round" />
          <path d="M16 26C21 31 30 29 33 14" stroke="#FACC15" strokeWidth="5" fill="none" strokeLinecap="round" />
          <circle cx="36" cy="14" r="2.5" fill="#78350F" />
        </svg>
      );
    default:
      return (
        <svg viewBox="0 0 48 48" className={className} aria-hidden="true">
          <path d="M24 40V18" stroke="#15803D" strokeWidth="3.5" strokeLinecap="round" />
          <path d="M24 24C14 24 10 16 14 10C20 10 24 16 24 24Z" fill="#22C55E" />
          <path d="M24 20C34 20 38 12 34 8C28 8 24 14 24 20Z" fill="#16A34A" />
        </svg>
      );
  }
}

export function TaskIcon({ code, className = "w-9 h-9" }: { code: string; className?: string }) {
  switch (code) {
    case "tractor_driving":
    case "tractor":
      return <Tractor className={`${className} text-farm-green`} />;
    case "irrigation":
    case "water_pump":
      return <Droplets className={`${className} text-farm-blue`} />;
    case "spraying":
    case "sprayer":
      return <Sparkles className={`${className} text-farm-amber`} />;
    case "repair":
      return <Wrench className={`${className} text-gray-800 dark:text-gray-200`} />;
    case "areca_climbing":
      return <Award className={`${className} text-farm-amber`} />;
    case "transplanting":
    case "sowing":
    case "weeding":
    case "harvesting":
      return <CropIcon code="paddy" className={className} />;
    default:
      return <Users className={`${className} text-farm-green`} />;
  }
}

export function EquipmentIcon({ code, className = "w-8 h-8" }: { code: string; className?: string }) {
  if (code === "tractor" || code === "power_tiller" || code === "harvester") {
    return <Tractor className={`${className} text-farm-green`} />;
  }
  if (code === "water_pump") {
    return <Droplets className={`${className} text-farm-blue`} />;
  }
  return <Wrench className={`${className} text-farm-amber`} />;
}

export function StatusBadge({
  status,
  label
}: {
  status: string;
  label: string;
}) {
  const s = status.toLowerCase();
  if (["confirmed", "paid", "present", "completed", "accepted", "accepted_by_worker"].includes(s)) {
    return (
      <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-farm-greenLight text-farm-green border-2 border-farm-green font-bold text-sm">
        <CheckCircle2 className="w-4 h-4 shrink-0" />
        {label}
      </span>
    );
  }
  if (["cancelled", "declined", "absent", "unpaid", "disputed"].includes(s)) {
    return (
      <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-farm-redLight text-farm-red border-2 border-farm-red font-bold text-sm">
        <XCircle className="w-4 h-4 shrink-0" />
        {label}
      </span>
    );
  }
  return (
    <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-farm-amberLight text-farm-amber border-2 border-farm-amber font-bold text-sm">
      <Clock className="w-4 h-4 shrink-0" />
      {label}
    </span>
  );
}

export function WorkerVacancyRow({
  filled,
  total
}: {
  filled: number;
  total: number;
}) {
  const capped = Math.min(total, 10);
  return (
    <div className="flex items-center gap-1 flex-wrap" aria-label={`${filled} of ${total} filled`}>
      {Array.from({ length: capped }).map((_, idx) => {
        const isFilled = idx < filled;
        return (
          <span
            key={idx}
            className={`inline-flex items-center justify-center w-7 h-7 rounded-full border-2 ${
              isFilled
                ? "bg-farm-green text-white border-farm-green"
                : "bg-white text-gray-500 border-gray-400"
            }`}
          >
            <User className="w-4 h-4" />
          </span>
        );
      })}
      {total > 10 && <span className="text-sm font-bold ml-1">+{total - 10}</span>}
    </div>
  );
}

export function WeatherBadge({
  rainWarning,
  tempMax,
  label
}: {
  rainWarning: boolean;
  tempMax?: number | null;
  label: string;
}) {
  return (
    <div
      className={`inline-flex items-center gap-2 px-3 py-1.5 rounded-xl border-2 text-sm font-bold ${
        rainWarning
          ? "bg-farm-amberLight text-farm-amber border-farm-amber"
          : "bg-farm-blueLight text-farm-blue border-farm-blue"
      }`}
    >
      {rainWarning ? <CloudRain className="w-5 h-5" /> : <Sun className="w-5 h-5" />}
      <span>{label}</span>
      {typeof tempMax === "number" && <span>{Math.round(tempMax)}°C</span>}
    </div>
  );
}

export {
  AlertTriangle,
  Banknote,
  Calendar,
  CheckCircle2,
  HelpCircle,
  MapPin,
  Phone,
  ShieldCheck,
  User,
  Users,
  XCircle
};
