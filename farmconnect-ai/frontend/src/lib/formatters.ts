import { SupportedLang } from "@/i18n";

const KANNADA_DIGITS = ["೦", "೧", "೨", "೩", "೪", "೫", "೬", "೭", "೮", "೯"];
const DEVANAGARI_DIGITS = ["०", "१", "२", "३", "४", "५", "६", "७", "८", "९"];

export function formatDigits(
  value: number | string,
  lang: SupportedLang,
  script: "latin" | "native" = "latin"
): string {
  const s = String(value);
  if (script !== "native" || lang === "en") return s;
  const table = lang === "kn" ? KANNADA_DIGITS : DEVANAGARI_DIGITS;
  return s.replace(/[0-9]/g, (d) => table[Number(d)] ?? d);
}

export function formatCurrency(
  amount: number,
  lang: SupportedLang,
  script: "latin" | "native" = "latin"
): string {
  const formatted = amount.toLocaleString("en-IN");
  return `₹${formatDigits(formatted, lang, script)}`;
}

export function spokenCurrency(amount: number, lang: SupportedLang): string {
  if (lang === "kn") return `${amount} ರೂಪಾಯಿ`;
  if (lang === "hi") return `${amount} रुपये`;
  return `${amount} rupees`;
}

export function formatDistance(
  km: number,
  lang: SupportedLang,
  script: "latin" | "native" = "latin"
): string {
  const rounded = Math.round(km * 10) / 10;
  const unit = lang === "kn" ? "ಕಿ.ಮೀ" : lang === "hi" ? "कि.मी." : "km";
  return `${formatDigits(rounded, lang, script)} ${unit}`;
}

export function formatRelativeDate(
  isoDate: string,
  lang: SupportedLang
): { label: string; isToday: boolean; isTomorrow: boolean; weekday: string } {
  const target = new Date(`${isoDate}T00:00:00`);
  const now = new Date();
  const today = new Date(now.getFullYear(), now.getMonth(), now.getDate());
  const diffDays = Math.round((target.getTime() - today.getTime()) / 86400000);
  const locale = lang === "kn" ? "kn-IN" : lang === "hi" ? "hi-IN" : "en-IN";
  const weekday = target.toLocaleDateString(locale, { weekday: "short" });
  const shortDate = target.toLocaleDateString(locale, { day: "numeric", month: "short" });

  if (diffDays === 0) {
    const t = lang === "kn" ? "ಇಂದು" : lang === "hi" ? "आज" : "Today";
    return { label: `${t} (${weekday})`, isToday: true, isTomorrow: false, weekday };
  }
  if (diffDays === 1) {
    const t = lang === "kn" ? "ನಾಳೆ" : lang === "hi" ? "कल" : "Tomorrow";
    return { label: `${t} (${weekday})`, isToday: false, isTomorrow: true, weekday };
  }
  return { label: `${weekday}, ${shortDate}`, isToday: false, isTomorrow: false, weekday };
}

export function playTapFeedback(kind: "tap" | "success" | "error" = "tap"): void {
  if (typeof window === "undefined") return;
  try {
    if ("vibrate" in navigator) {
      navigator.vibrate(kind === "error" ? [40, 30, 40] : 18);
    }
    const AudioCtx =
      window.AudioContext ||
      (window as unknown as { webkitAudioContext?: typeof AudioContext }).webkitAudioContext;
    if (!AudioCtx) return;
    const ctx = new AudioCtx();
    const osc = ctx.createOscillator();
    const gain = ctx.createGain();
    osc.type = "sine";
    osc.frequency.value = kind === "success" ? 660 : kind === "error" ? 260 : 440;
    gain.gain.value = 0.04;
    osc.connect(gain);
    gain.connect(ctx.destination);
    osc.start();
    osc.stop(ctx.currentTime + (kind === "tap" ? 0.05 : 0.11));
  } catch {
    // Ignore audio context restrictions before user gesture
  }
}
