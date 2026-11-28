/** Asosiy “Liquid Glass” qurilish bloklari. */
import { motion } from "framer-motion";
import type { ButtonHTMLAttributes, ReactNode } from "react";

import { haptic } from "../lib/telegram";

export function cx(...parts: (string | false | null | undefined)[]): string {
  return parts.filter(Boolean).join(" ");
}

export function Card({
  children,
  className,
  strong,
  onClick,
}: {
  children: ReactNode;
  className?: string;
  strong?: boolean;
  onClick?: () => void;
}) {
  const classes = cx(strong ? "glass-strong" : "glass", "rounded-[26px]", className);
  if (onClick) {
    return (
      <motion.button
        type="button"
        whileTap={{ scale: 0.98 }}
        onClick={() => {
          haptic.tap();
          onClick();
        }}
        className={cx(classes, "block w-full text-left")}
      >
        {children}
      </motion.button>
    );
  }
  return <div className={classes}>{children}</div>;
}

type ButtonProps = ButtonHTMLAttributes<HTMLButtonElement> & {
  variant?: "primary" | "glass" | "ghost" | "danger";
  size?: "md" | "sm";
  loading?: boolean;
};

export function Button({
  variant = "primary",
  size = "md",
  loading,
  className,
  children,
  disabled,
  onClick,
  ...rest
}: ButtonProps) {
  const styles = {
    primary: "bg-accent text-on-accent shadow-[0_8px_20px_-10px_var(--accent)]",
    glass: "glass text-ink",
    ghost: "text-link",
    danger: "glass text-danger",
  }[variant];
  return (
    <button
      type="button"
      disabled={disabled || loading}
      onClick={(event) => {
        haptic.tap();
        onClick?.(event);
      }}
      className={cx(
        "inline-flex items-center justify-center gap-2 rounded-2xl font-semibold transition active:scale-[0.97] disabled:opacity-50",
        size === "md" ? "h-12 px-5 text-[15px]" : "h-9 px-3.5 text-[13px]",
        styles,
        className,
      )}
      {...rest}
    >
      {loading ? <Spinner /> : children}
    </button>
  );
}

export function Spinner({ className }: { className?: string }) {
  return (
    <span
      role="status"
      aria-label="Yuklanmoqda"
      className={cx("inline-block size-5 animate-spin rounded-full border-2 border-current border-t-transparent", className)}
    />
  );
}

export function Segmented<T extends string>({
  options,
  value,
  onChange,
  layoutId,
}: {
  options: readonly { value: T; label: string }[];
  value: T;
  onChange: (value: T) => void;
  layoutId: string;
}) {
  return (
    <div className="glass flex gap-1 rounded-2xl p-1" role="tablist">
      {options.map((option) => {
        const active = option.value === value;
        return (
          <button
            key={option.value}
            type="button"
            role="tab"
            aria-selected={active}
            onClick={() => {
              if (!active) haptic.select();
              onChange(option.value);
            }}
            className={cx(
              "relative flex-1 rounded-xl px-2 py-2 text-[13px] font-semibold transition-colors",
              active ? "text-on-accent" : "text-muted",
            )}
          >
            {active && (
              <motion.span
                layoutId={layoutId}
                className="absolute inset-0 rounded-xl bg-accent"
                transition={{ type: "spring", stiffness: 500, damping: 38 }}
              />
            )}
            <span className="relative">{option.label}</span>
          </button>
        );
      })}
    </div>
  );
}

/** Gorizontal aylantiriladigan “chip”lar (janrlar, saralash). */
export function Chips<T extends string | number>({
  options,
  value,
  onChange,
}: {
  options: readonly { value: T; label: string }[];
  value: T;
  onChange: (value: T) => void;
}) {
  return (
    <div className="no-scrollbar -mx-4 flex gap-2 overflow-x-auto px-4 pb-1">
      {options.map((option) => {
        const active = option.value === value;
        return (
          <button
            key={String(option.value)}
            type="button"
            onClick={() => {
              if (!active) haptic.select();
              onChange(option.value);
            }}
            className={cx(
              "shrink-0 rounded-full px-3.5 py-2 text-[13px] font-medium whitespace-nowrap transition",
              active ? "bg-accent text-on-accent" : "glass text-ink",
            )}
          >
            {option.label}
          </button>
        );
      })}
    </div>
  );
}

export function ProgressBar({ value, className }: { value: number; className?: string }) {
  const percent = Math.max(0, Math.min(100, value));
  return (
    <div
      className={cx("h-2 overflow-hidden rounded-full bg-hairline", className)}
      role="progressbar"
      aria-valuenow={Math.round(percent)}
      aria-valuemin={0}
      aria-valuemax={100}
    >
      <motion.div
        className="h-full rounded-full bg-accent"
        initial={{ width: 0 }}
        animate={{ width: `${percent}%` }}
        transition={{ duration: 0.8, ease: [0.22, 1, 0.36, 1] }}
      />
    </div>
  );
}

export function ProgressRing({
  value,
  size = 76,
  stroke = 8,
  children,
}: {
  value: number;
  size?: number;
  stroke?: number;
  children?: ReactNode;
}) {
  const radius = (size - stroke) / 2;
  const circumference = 2 * Math.PI * radius;
  const percent = Math.max(0, Math.min(100, value));
  return (
    <div className="relative shrink-0" style={{ width: size, height: size }}>
      <svg width={size} height={size} className="-rotate-90" aria-hidden="true">
        <circle cx={size / 2} cy={size / 2} r={radius} stroke="var(--hairline)" strokeWidth={stroke} fill="none" />
        <motion.circle
          cx={size / 2}
          cy={size / 2}
          r={radius}
          stroke="var(--accent)"
          strokeWidth={stroke}
          strokeLinecap="round"
          fill="none"
          strokeDasharray={circumference}
          initial={{ strokeDashoffset: circumference }}
          animate={{ strokeDashoffset: circumference * (1 - percent / 100) }}
          transition={{ duration: 1, ease: [0.22, 1, 0.36, 1] }}
        />
      </svg>
      <div className="absolute inset-0 flex items-center justify-center">{children}</div>
    </div>
  );
}

export function Skeleton({ className }: { className?: string }) {
  return <div className={cx("animate-pulse rounded-2xl bg-hairline", className)} />;
}

export function SectionTitle({ children, action }: { children: ReactNode; action?: ReactNode }) {
  return (
    <div className="mt-6 mb-2.5 flex items-center justify-between px-1">
      <h2 className="text-[17px] font-bold tracking-tight">{children}</h2>
      {action}
    </div>
  );
}

export function Stat({ value, label }: { value: ReactNode; label: string }) {
  return (
    <div className="min-w-0">
      <div className="text-[22px] leading-tight font-bold tracking-tight tabular-nums">{value}</div>
      <div className="mt-0.5 text-[12px] text-muted">{label}</div>
    </div>
  );
}
