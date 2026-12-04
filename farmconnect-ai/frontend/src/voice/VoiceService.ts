import { getSpeechLang, SupportedLang } from "@/i18n";
import commandsDict from "./commands.json";

export type VoiceCommandAction = keyof typeof commandsDict;

export interface VoiceRecognitionResult {
  transcript: string;
  confidence: number;
  command: VoiceCommandAction | null;
}

export interface VoiceService {
  isSttSupported(): boolean;
  isTtsSupported(): boolean;
  hasVoiceForLang(lang: SupportedLang): boolean;
  speak(text: string, lang: SupportedLang, rate?: number): void;
  stopSpeaking(): void;
  startListening(
    lang: SupportedLang,
    onResult: (res: VoiceRecognitionResult) => void,
    onError: (reason: string) => void
  ): () => void;
}

export function matchVoiceCommand(transcript: string): VoiceCommandAction | null {
  const norm = transcript.trim().toLowerCase();
  if (!norm) return null;
  for (const [action, langs] of Object.entries(commandsDict)) {
    for (const phrases of Object.values(langs)) {
      for (const phrase of phrases) {
        if (norm.includes(phrase.toLowerCase())) {
          return action as VoiceCommandAction;
        }
      }
    }
  }
  return null;
}

export class BrowserVoiceService implements VoiceService {
  isSttSupported(): boolean {
    if (typeof window === "undefined") return false;
    const w = window as unknown as {
      SpeechRecognition?: unknown;
      webkitSpeechRecognition?: unknown;
    };
    return Boolean(w.SpeechRecognition || w.webkitSpeechRecognition);
  }

  isTtsSupported(): boolean {
    return typeof window !== "undefined" && "speechSynthesis" in window;
  }

  hasVoiceForLang(lang: SupportedLang): boolean {
    if (!this.isTtsSupported()) return false;
    const target = getSpeechLang(lang).toLowerCase();
    const voices = window.speechSynthesis.getVoices();
    if (!voices.length) return true; // Voices load asynchronously on some browsers
    return voices.some(
      (v) => v.lang.toLowerCase() === target || v.lang.toLowerCase().startsWith(lang)
    );
  }

  speak(text: string, lang: SupportedLang, rate = 0.95): void {
    if (!this.isTtsSupported() || !text.trim()) return;
    try {
      window.speechSynthesis.cancel();
      const utter = new SpeechSynthesisUtterance(text);
      utter.lang = getSpeechLang(lang);
      utter.rate = rate;
      const voices = window.speechSynthesis.getVoices();
      const preferred =
        voices.find((v) => v.lang.toLowerCase() === utter.lang.toLowerCase()) ||
        voices.find((v) => v.lang.toLowerCase().startsWith(lang));
      if (preferred) {
        utter.voice = preferred;
      }
      window.speechSynthesis.speak(utter);
    } catch {
      // Fail gracefully if speech synthesis is blocked
    }
  }

  stopSpeaking(): void {
    if (this.isTtsSupported()) {
      window.speechSynthesis.cancel();
    }
  }

  startListening(
    lang: SupportedLang,
    onResult: (res: VoiceRecognitionResult) => void,
    onError: (reason: string) => void
  ): () => void {
    if (!this.isSttSupported()) {
      onError("stt_unsupported");
      return () => {};
    }
    const w = window as unknown as {
      SpeechRecognition?: new () => SpeechRecognitionInstance;
      webkitSpeechRecognition?: new () => SpeechRecognitionInstance;
    };
    const Rec = w.SpeechRecognition || w.webkitSpeechRecognition;
    if (!Rec) {
      onError("stt_unsupported");
      return () => {};
    }

    const recognition = new Rec();
    recognition.lang = getSpeechLang(lang);
    recognition.interimResults = false;
    recognition.maxAlternatives = 1;

    recognition.onresult = (event) => {
      const alt = event.results?.[0]?.[0];
      const transcript = alt?.transcript || "";
      const confidence = typeof alt?.confidence === "number" && alt.confidence > 0 ? alt.confidence : 0.85;
      onResult({
        transcript,
        confidence,
        command: matchVoiceCommand(transcript)
      });
    };

    recognition.onerror = (ev) => {
      onError(ev.error || "mic_error");
    };

    try {
      recognition.start();
    } catch {
      onError("mic_start_failed");
    }

    return () => {
      try {
        recognition.stop();
      } catch {
        // Ignore stop errors
      }
    };
  }
}

interface SpeechRecognitionInstance {
  lang: string;
  interimResults: boolean;
  maxAlternatives: number;
  onresult: ((ev: { results: ArrayLike<ArrayLike<{ transcript: string; confidence: number }>> }) => void) | null;
  onerror: ((ev: { error?: string }) => void) | null;
  start(): void;
  stop(): void;
}

// Pluggable factory: swap BrowserVoiceService for ServerVoiceService when NEXT_PUBLIC_VOICE_PROVIDER=server
export function createVoiceService(): VoiceService {
  return new BrowserVoiceService();
}
