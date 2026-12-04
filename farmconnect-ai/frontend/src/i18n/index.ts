import en from "./en.json";
import hi from "./hi.json";
import kn from "./kn.json";

export type SupportedLang = "kn" | "hi" | "en";

export const LANGUAGES: Array<{
  code: SupportedLang;
  nativeName: string;
  speechCode: string;
}> = [
  { code: "kn", nativeName: "ಕನ್ನಡ", speechCode: "kn-IN" },
  { code: "hi", nativeName: "हिंदी", speechCode: "hi-IN" },
  { code: "en", nativeName: "English", speechCode: "en-IN" }
];

// Additional languages (te, ta, ml, tcy) can be added by importing one JSON file here.
export const TRANSLATIONS: Record<SupportedLang, typeof en> = {
  kn,
  hi,
  en
};

export function getSpeechLang(lang: SupportedLang): string {
  return LANGUAGES.find((l) => l.code === lang)?.speechCode ?? "kn-IN";
}

export function tPath(lang: SupportedLang, path: string): string {
  const parts = path.split(".");
  let cur: unknown = TRANSLATIONS[lang] ?? TRANSLATIONS.kn;
  for (const p of parts) {
    if (cur && typeof cur === "object" && p in cur) {
      cur = (cur as Record<string, unknown>)[p];
    } else {
      cur = undefined;
      break;
    }
  }
  if (typeof cur === "string") return cur;

  // Fallback to English if key missing
  let fallback: unknown = TRANSLATIONS.en;
  for (const p of parts) {
    if (fallback && typeof fallback === "object" && p in fallback) {
      fallback = (fallback as Record<string, unknown>)[p];
    } else {
      return path;
    }
  }
  return typeof fallback === "string" ? fallback : path;
}
