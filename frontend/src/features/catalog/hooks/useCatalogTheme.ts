import { useEffect, useState } from "react";

export type CatalogTheme = "light" | "dark";

const STORAGE_KEY = "karfansa-catalog-theme";

function systemTheme(): CatalogTheme {
  if (typeof window === "undefined" || typeof window.matchMedia !== "function") return "light";
  return window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
}

function readStoredTheme(): CatalogTheme | null {
  try {
    const value = localStorage.getItem(STORAGE_KEY);
    return value === "light" || value === "dark" ? value : null;
  } catch {
    return null;
  }
}

export function resolveInitialTheme(): CatalogTheme {
  return readStoredTheme() ?? systemTheme();
}

export function useCatalogTheme() {
  const [theme, setThemeState] = useState<CatalogTheme>(resolveInitialTheme);
  const [manual, setManual] = useState(() => readStoredTheme() !== null);

  useEffect(() => {
    if (manual || typeof window.matchMedia !== "function") return;
    const media = window.matchMedia("(prefers-color-scheme: dark)");
    const onChange = () => setThemeState(media.matches ? "dark" : "light");
    media.addEventListener("change", onChange);
    return () => media.removeEventListener("change", onChange);
  }, [manual]);

  function setTheme(next: CatalogTheme) {
    setManual(true);
    setThemeState(next);
    try {
      localStorage.setItem(STORAGE_KEY, next);
    } catch {
      // Ignore private-mode storage failures.
    }
  }

  function toggleTheme() {
    setTheme(theme === "dark" ? "light" : "dark");
  }

  return { theme, setTheme, toggleTheme };
}
