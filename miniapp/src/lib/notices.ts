/** Mukofot va xabarlar (toast) uchun kichik global holat — React’ga `useSyncExternalStore` orqali. */
import { useSyncExternalStore } from "react";

import { haptic } from "./telegram";

export interface Notice {
  id: number;
  text: string;
  tone: "reward" | "info" | "error";
}

let items: Notice[] = [];
let nextId = 1;
const listeners = new Set<() => void>();

function emit(): void {
  for (const listener of listeners) listener();
}

/** Server matnlari botdagi bilan bir xil; ehtiyot uchun HTML teglari olib tashlanadi. */
function plain(text: string): string {
  return text.replace(/<[^>]+>/g, "").trim();
}

export function push(text: string, tone: Notice["tone"] = "info", ttl = 4200): void {
  const notice = { id: nextId++, text: plain(text), tone };
  items = [...items, notice].slice(-4);
  emit();
  window.setTimeout(() => dismiss(notice.id), ttl);
}

export function notify(notices: readonly string[] | undefined): void {
  if (!notices?.length) return;
  haptic.success();
  notices.forEach((text, index) => window.setTimeout(() => push(text, "reward", 5200), index * 260));
}

export function dismiss(id: number): void {
  items = items.filter((item) => item.id !== id);
  emit();
}

export function useNotices(): Notice[] {
  return useSyncExternalStore(
    (listener) => {
      listeners.add(listener);
      return () => listeners.delete(listener);
    },
    () => items,
  );
}
