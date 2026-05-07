import { getSettings } from "$lib/api";

export type Theme = "system" | "light" | "dark";

export async function applyTheme(theme?: Theme) {
  const t = theme ?? (await getSettings().then((s) => s.theme).catch(() => "system"));
  const el = document.documentElement;
  el.removeAttribute("data-theme");
  if (t !== "system") {
    el.setAttribute("data-theme", t);
  }
}
