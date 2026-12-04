"use client";

import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { SupportedLang } from "@/i18n";
import { createVoiceService, VoiceRecognitionResult } from "./VoiceService";

export interface UseVoiceOptions {
  lang: SupportedLang;
  voiceSpeed?: number;
  autoRead?: boolean;
  onResult?: (res: VoiceRecognitionResult) => void;
  onError?: (err: string) => void;
}

export function useVoice({
  lang,
  voiceSpeed = 0.95,
  autoRead = true,
  onResult,
  onError
}: UseVoiceOptions) {
  const service = useMemo(() => createVoiceService(), []);
  const [isListening, setIsListening] = useState(false);
  const [lastTranscript, setLastTranscript] = useState("");
  const [lastSpoken, setLastSpoken] = useState("");
  const [sttSupported, setSttSupported] = useState(true);
  const [ttsSupported, setTtsSupported] = useState(true);
  const [hasLangVoice, setHasLangVoice] = useState(true);
  const stopRef = useRef<(() => void) | null>(null);

  useEffect(() => {
    setSttSupported(service.isSttSupported());
    setTtsSupported(service.isTtsSupported());
    setHasLangVoice(service.hasVoiceForLang(lang));
  }, [service, lang]);

  const speak = useCallback(
    (text: string) => {
      setLastSpoken(text);
      service.speak(text, lang, voiceSpeed);
    },
    [service, lang, voiceSpeed]
  );

  const speakIfAuto = useCallback(
    (text: string) => {
      setLastSpoken(text);
      if (autoRead) {
        service.speak(text, lang, voiceSpeed);
      }
    },
    [autoRead, service, lang, voiceSpeed]
  );

  const repeat = useCallback(() => {
    if (lastSpoken) {
      service.speak(lastSpoken, lang, voiceSpeed);
    }
  }, [lastSpoken, service, lang, voiceSpeed]);

  const stopSpeaking = useCallback(() => {
    service.stopSpeaking();
  }, [service]);

  const toggleListening = useCallback(() => {
    if (isListening) {
      stopRef.current?.();
      stopRef.current = null;
      setIsListening(false);
      return;
    }
    service.stopSpeaking();
    setIsListening(true);
    stopRef.current = service.startListening(
      lang,
      (res) => {
        setIsListening(false);
        setLastTranscript(res.transcript);
        onResult?.(res);
      },
      (err) => {
        setIsListening(false);
        onError?.(err);
      }
    );
  }, [isListening, lang, onError, onResult, service]);

  return {
    isListening,
    lastTranscript,
    lastSpoken,
    sttSupported,
    ttsSupported,
    hasLangVoice,
    speak,
    speakIfAuto,
    repeat,
    stopSpeaking,
    toggleListening
  };
}
