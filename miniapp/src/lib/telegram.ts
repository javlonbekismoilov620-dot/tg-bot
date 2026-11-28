/**
 * Telegram Mini App SDK ustidan yupqa, tiplangan qatlam.
 * Barcha chaqiriqlar SDK versiyasi eski bo‘lsa ham xavfsiz (mavjudligi tekshiriladi).
 */

type HapticImpact = "light" | "medium" | "heavy" | "rigid" | "soft";
type HapticNotice = "error" | "success" | "warning";

interface BackButton {
  show(): void;
  hide(): void;
  onClick(cb: () => void): void;
  offClick(cb: () => void): void;
}

interface WebApp {
  initData: string;
  initDataUnsafe: { start_param?: string; user?: { id: number; first_name: string } };
  version: string;
  platform: string;
  colorScheme: "light" | "dark";
  ready(): void;
  expand(): void;
  close(): void;
  isVersionAtLeast(version: string): boolean;
  setHeaderColor?(color: string): void;
  setBackgroundColor?(color: string): void;
  disableVerticalSwipes?(): void;
  openLink(url: string, options?: { try_instant_view?: boolean }): void;
  openTelegramLink(url: string): void;
  showConfirm?(message: string, callback: (ok: boolean) => void): void;
  onEvent(event: string, cb: () => void): void;
  offEvent(event: string, cb: () => void): void;
  BackButton: BackButton;
  HapticFeedback?: {
    impactOccurred(style: HapticImpact): void;
    notificationOccurred(type: HapticNotice): void;
    selectionChanged(): void;
  };
}

declare global {
  interface Window {
    Telegram?: { WebApp?: WebApp };
  }
}

export const tg: WebApp | undefined = window.Telegram?.WebApp;

/** Server shu satr imzosini tekshiradi (`Authorization: tma <initData>`). */
export const initData: string = tg?.initData ?? "";

export const isInsideTelegram = initData.length > 0;

export function startParam(): string | undefined {
  return tg?.initDataUnsafe.start_param;
}

function applyColorScheme(): void {
  const scheme =
    tg?.colorScheme ?? (window.matchMedia?.("(prefers-color-scheme: dark)").matches ? "dark" : "light");
  document.documentElement.dataset.theme = scheme;
}

export function initTelegram(): void {
  applyColorScheme();
  if (!tg) return;
  tg.ready();
  tg.expand();
  try {
    tg.setHeaderColor?.("bg_color");
    tg.setBackgroundColor?.("bg_color");
    // Ro‘yxatni pastga surganda ilova tasodifan yopilmasin (Bot API 7.7+).
    if (tg.isVersionAtLeast("7.7")) tg.disableVerticalSwipes?.();
  } catch {
    /* eski klientlar — e’tiborsiz */
  }
  tg.onEvent("themeChanged", applyColorScheme);
}

export const haptic = {
  tap: () => tg?.HapticFeedback?.impactOccurred("light"),
  select: () => tg?.HapticFeedback?.selectionChanged(),
  success: () => tg?.HapticFeedback?.notificationOccurred("success"),
  error: () => tg?.HapticFeedback?.notificationOccurred("error"),
};

export function openExternal(url: string): void {
  if (!tg) {
    window.open(url, "_blank", "noopener,noreferrer");
    return;
  }
  if (url.startsWith("https://t.me/")) tg.openTelegramLink(url);
  else tg.openLink(url);
}

export function closeApp(): void {
  tg?.close();
}

/** Telegram’ning tizim “Orqaga” tugmasi (sarlavhadagi). */
export function bindBackButton(visible: boolean, onBack: () => void): () => void {
  if (!tg) return () => {};
  if (visible) tg.BackButton.show();
  else tg.BackButton.hide();
  tg.BackButton.onClick(onBack);
  return () => tg.BackButton.offClick(onBack);
}

/** Tasdiqlash oynasi (Telegram’ning tizim dialogi, bo‘lmasa — brauzer). */
export function confirmDialog(message: string): Promise<boolean> {
  return new Promise((resolve) => {
    if (tg?.showConfirm && tg.isVersionAtLeast("6.2")) tg.showConfirm(message, resolve);
    else resolve(window.confirm(message));
  });
}
