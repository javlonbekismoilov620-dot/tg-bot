/** Admin formalari uchun ixcham qurilish bloklari. */
import type { InputHTMLAttributes, ReactNode, TextareaHTMLAttributes } from "react";

import { haptic } from "../../lib/telegram";
import { cx } from "../../ui/primitives";

const INPUT =
  "glass w-full rounded-xl px-3.5 text-[15px] outline-none placeholder:text-muted focus:ring-2 focus:ring-[var(--accent)]";

export function Field({ label, hint, children }: { label: string; hint?: string; children: ReactNode }) {
  return (
    <label className="block">
      <span className="mb-1.5 block px-1 text-[13px] font-semibold text-muted">{label}</span>
      {children}
      {hint && <span className="mt-1 block px-1 text-[12px] text-muted">{hint}</span>}
    </label>
  );
}

export function Input(props: InputHTMLAttributes<HTMLInputElement>) {
  return <input {...props} className={cx(INPUT, "h-11", props.className)} />;
}

export function TextArea(props: TextareaHTMLAttributes<HTMLTextAreaElement>) {
  return <textarea {...props} className={cx(INPUT, "min-h-28 py-3 leading-relaxed", props.className)} />;
}

export function Select({
  value,
  onChange,
  options,
}: {
  value: string;
  onChange: (value: string) => void;
  options: readonly { value: string; label: string }[];
}) {
  return (
    <select value={value} onChange={(event) => onChange(event.target.value)} className={cx(INPUT, "h-11 appearance-none")}>
      {options.map((option) => (
        <option key={option.value} value={option.value}>
          {option.label}
        </option>
      ))}
    </select>
  );
}

export function Switch({ label, checked, onChange }: { label: string; checked: boolean; onChange: (v: boolean) => void }) {
  return (
    <button
      type="button"
      role="switch"
      aria-checked={checked}
      onClick={() => {
        haptic.select();
        onChange(!checked);
      }}
      className="flex w-full items-center justify-between gap-3 py-2 text-left text-[15px] font-semibold"
    >
      {label}
      <span className={cx("relative h-[28px] w-[48px] shrink-0 rounded-full transition-colors", checked ? "bg-accent" : "bg-hairline")}>
        <span
          className={cx(
            "absolute top-[3px] size-[22px] rounded-full bg-white shadow transition-transform",
            checked ? "translate-x-[23px]" : "translate-x-[3px]",
          )}
        />
      </span>
    </button>
  );
}

export function Badge({ children, tone = "muted" }: { children: ReactNode; tone?: "muted" | "accent" | "danger" | "success" }) {
  const styles = {
    muted: "bg-hairline text-muted",
    accent: "bg-soft text-accent",
    danger: "bg-[color-mix(in_srgb,var(--danger)_14%,transparent)] text-danger",
    success: "bg-[color-mix(in_srgb,var(--success)_14%,transparent)] text-success",
  }[tone];
  return <span className={cx("inline-flex items-center rounded-full px-2 py-0.5 text-[11px] font-bold", styles)}>{children}</span>;
}

/** Bo‘sh qator → null, matndagi raqam → son. */
export const nullable = (value: string): string | null => (value.trim() ? value.trim() : null);
export const numberOrNull = (value: string): number | null => {
  const n = Number.parseInt(value, 10);
  return Number.isFinite(n) ? n : null;
};

export function Pager({ page, pages, onPage }: { page: number; pages: number; onPage: (page: number) => void }) {
  if (pages <= 1) return null;
  return (
    <div className="mt-3 flex items-center justify-between px-1 text-[13px] font-semibold">
      <button type="button" disabled={page === 0} onClick={() => onPage(page - 1)} className="rounded-xl px-3 py-2 text-link disabled:opacity-30">
        ← Oldingi
      </button>
      <span className="text-muted tabular-nums">
        {page + 1} / {pages}
      </span>
      <button
        type="button"
        disabled={page + 1 >= pages}
        onClick={() => onPage(page + 1)}
        className="rounded-xl px-3 py-2 text-link disabled:opacity-30"
      >
        Keyingi →
      </button>
    </div>
  );
}
