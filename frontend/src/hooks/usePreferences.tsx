import React, { createContext, useContext, useEffect, useState } from "react";
import { api } from "../services/api";
import { LanguageCode, PreferenceLanguage, UserPreferences } from "../types";

interface PreferencesContextValue {
  prefLang: PreferenceLanguage;
  lang: LanguageCode;
  setLang: (lang: PreferenceLanguage) => Promise<void>;
  prefs: UserPreferences;
  updatePrefs: (patch: Partial<UserPreferences>) => Promise<void>;
  health: any;
  refreshHealth: () => Promise<void>;
}

const DEFAULT_PREFS: UserPreferences = {
  preferred_language: "auto",
  timezone: "Asia/Kolkata",
  currency: "INR",
  show_demo_data: true,
  use_demo_reference_date: true,
};

const PreferencesContext = createContext<PreferencesContextValue>({
  prefLang: "auto",
  lang: "en",
  setLang: async () => {},
  prefs: DEFAULT_PREFS,
  updatePrefs: async () => {},
  health: null,
  refreshHealth: async () => {},
});

export function PreferencesProvider({ children }: { children: React.ReactNode }) {
  const [prefs, setPrefs] = useState<UserPreferences>(DEFAULT_PREFS);
  const [health, setHealth] = useState<any>(null);

  const refreshHealth = async () => {
    try {
      const h = await api.health();
      setHealth(h);
    } catch {
      // handled gracefully by pages
    }
  };

  useEffect(() => {
    api
      .getPreferences()
      .then((p) => setPrefs(p))
      .catch(() => {});
    refreshHealth();
  }, []);

  const updatePrefs = async (patch: Partial<UserPreferences>) => {
    const updated = await api.updatePreferences(patch);
    setPrefs(updated);
  };

  const setLang = async (nextPref: PreferenceLanguage) => {
    setPrefs((prev) => ({ ...prev, preferred_language: nextPref }));
    try {
      const updated = await api.updatePreferences({ preferred_language: nextPref });
      setPrefs(updated);
    } catch {
      // keep local UI selection if backend is temporarily unreachable
    }
  };

  const effectiveUiLang: LanguageCode =
    prefs.preferred_language === "auto" ? "en" : prefs.preferred_language;

  return (
    <PreferencesContext.Provider
      value={{
        prefLang: prefs.preferred_language,
        lang: effectiveUiLang,
        setLang,
        prefs,
        updatePrefs,
        health,
        refreshHealth,
      }}
    >
      {children}
    </PreferencesContext.Provider>
  );
}

export function usePreferences() {
  return useContext(PreferencesContext);
}
