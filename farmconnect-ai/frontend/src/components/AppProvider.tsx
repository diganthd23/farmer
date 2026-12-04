"use client";

import React, { createContext, useCallback, useContext, useEffect, useState } from "react";
import { SupportedLang, tPath } from "@/i18n";
import { apiFetch, flushOfflineQueue } from "@/lib/api";

export interface AuthUser {
  id: string;
  phone: string;
  full_name: string;
  avatar_icon: string;
  phone_verified: boolean;
  roles: string[];
  preferred_lang: SupportedLang;
  low_literacy_mode: boolean;
  auto_read: boolean;
  voice_speed: number;
  text_scale: "normal" | "large" | "xlarge";
  theme: "sunlight" | "dark";
  numeral_script: "latin" | "native";
  location_consent: boolean;
  data_consent: boolean;
  is_simulated: boolean;
}

interface AppContextValue {
  lang: SupportedLang;
  setLang: (l: SupportedLang) => void;
  t: (path: string) => string;
  token: string | null;
  user: AuthUser | null;
  setAuth: (token: string, refreshToken: string, user: AuthUser) => void;
  refreshUser: () => Promise<void>;
  logout: () => void;
  lowLiteracy: boolean;
  setLowLiteracy: (v: boolean) => void;
  autoRead: boolean;
  setAutoRead: (v: boolean) => void;
  voiceSpeed: number;
  setVoiceSpeed: (v: number) => void;
  theme: "sunlight" | "dark";
  setTheme: (v: "sunlight" | "dark") => void;
  numeralScript: "latin" | "native";
  setNumeralScript: (v: "latin" | "native") => void;
  isOnline: boolean;
}

const AppContext = createContext<AppContextValue | null>(null);

export function AppProvider({ children }: { children: React.ReactNode }) {
  const [lang, setLangState] = useState<SupportedLang>("kn");
  const [token, setToken] = useState<string | null>(null);
  const [user, setUser] = useState<AuthUser | null>(null);
  const [lowLiteracy, setLowLiteracy] = useState(true);
  const [autoRead, setAutoRead] = useState(true);
  const [voiceSpeed, setVoiceSpeed] = useState(0.95);
  const [theme, setTheme] = useState<"sunlight" | "dark">("sunlight");
  const [numeralScript, setNumeralScript] = useState<"latin" | "native">("latin");
  const [isOnline, setIsOnline] = useState(true);

  useEffect(() => {
    const savedLang = localStorage.getItem("fc_lang") as SupportedLang | null;
    if (savedLang && ["kn", "hi", "en"].includes(savedLang)) {
      setLangState(savedLang);
    }
    const savedToken = localStorage.getItem("fc_token");
    const savedUser = localStorage.getItem("fc_user");
    if (savedToken) setToken(savedToken);
    if (savedUser) {
      try {
        const parsed = JSON.parse(savedUser) as AuthUser;
        setUser(parsed);
        setLowLiteracy(parsed.low_literacy_mode);
        setAutoRead(parsed.auto_read);
        setVoiceSpeed(parsed.voice_speed);
        setTheme(parsed.theme);
        setNumeralScript(parsed.numeral_script);
      } catch {
        // Ignore corrupt local user
      }
    }

    setIsOnline(navigator.onLine);
    if ("serviceWorker" in navigator) {
      navigator.serviceWorker.register("/sw.js").catch(() => {});
    }
    const onOnline = () => {
      setIsOnline(true);
      flushOfflineQueue(localStorage.getItem("fc_token"));
    };
    const onOffline = () => setIsOnline(false);
    window.addEventListener("online", onOnline);
    window.addEventListener("offline", onOffline);
    return () => {
      window.removeEventListener("online", onOnline);
      window.removeEventListener("offline", onOffline);
    };
  }, []);

  useEffect(() => {
    if (theme === "dark") {
      document.documentElement.classList.add("dark");
    } else {
      document.documentElement.classList.remove("dark");
    }
  }, [theme]);

  const setLang = useCallback(
    (newLang: SupportedLang) => {
      setLangState(newLang);
      localStorage.setItem("fc_lang", newLang);
      if (token) {
        apiFetch<AuthUser>("/users/me", {
          method: "PATCH",
          token,
          lang: newLang,
          body: JSON.stringify({ preferred_lang: newLang })
        })
          .then((u) => {
            setUser(u);
            localStorage.setItem("fc_user", JSON.stringify(u));
          })
          .catch(() => {});
      }
    },
    [token]
  );

  const setAuth = useCallback((newToken: string, refreshToken: string, newUser: AuthUser) => {
    setToken(newToken);
    setUser(newUser);
    setLangState(newUser.preferred_lang || "kn");
    setLowLiteracy(newUser.low_literacy_mode);
    setAutoRead(newUser.auto_read);
    setVoiceSpeed(newUser.voice_speed);
    setTheme(newUser.theme);
    setNumeralScript(newUser.numeral_script);
    localStorage.setItem("fc_token", newToken);
    localStorage.setItem("fc_refresh", refreshToken);
    localStorage.setItem("fc_user", JSON.stringify(newUser));
    localStorage.setItem("fc_lang", newUser.preferred_lang || "kn");
  }, []);

  const refreshUser = useCallback(async () => {
    if (!token) return;
    const u = await apiFetch<AuthUser>("/users/me", { token, lang });
    setUser(u);
    localStorage.setItem("fc_user", JSON.stringify(u));
  }, [lang, token]);

  const logout = useCallback(() => {
    setToken(null);
    setUser(null);
    localStorage.removeItem("fc_token");
    localStorage.removeItem("fc_refresh");
    localStorage.removeItem("fc_user");
  }, []);

  const t = useCallback((path: string) => tPath(lang, path), [lang]);

  return (
    <AppContext.Provider
      value={{
        lang,
        setLang,
        t,
        token,
        user,
        setAuth,
        refreshUser,
        logout,
        lowLiteracy,
        setLowLiteracy,
        autoRead,
        setAutoRead,
        voiceSpeed,
        setVoiceSpeed,
        theme,
        setTheme,
        numeralScript,
        setNumeralScript,
        isOnline
      }}
    >
      {children}
    </AppContext.Provider>
  );
}

export function useApp() {
  const ctx = useContext(AppContext);
  if (!ctx) {
    throw new Error("useApp must be used inside AppProvider");
  }
  return ctx;
}
