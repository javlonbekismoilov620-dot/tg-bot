import { motion } from "framer-motion";
import type { ReactNode } from "react";
import { useLocation, useNavigate } from "react-router-dom";

import { haptic } from "../lib/telegram";
import { T } from "../texts";
import { HomeIcon, LibraryIcon, ProfileIcon, ShelfIcon, StatsIcon } from "./Icons";
import { cx } from "./primitives";

export const TAB_ROOTS = ["/", "/library", "/shelf", "/stats", "/profile"] as const;

const TABS = [
  { path: "/", label: T.tabs.home, Icon: HomeIcon },
  { path: "/library", label: T.tabs.library, Icon: LibraryIcon },
  { path: "/shelf", label: T.tabs.shelf, Icon: ShelfIcon },
  { path: "/stats", label: T.tabs.stats, Icon: StatsIcon },
  { path: "/profile", label: T.tabs.profile, Icon: ProfileIcon },
] as const;

export function Page({
  title,
  subtitle,
  action,
  children,
}: {
  title?: string;
  subtitle?: ReactNode;
  action?: ReactNode;
  children: ReactNode;
}) {
  return (
    <motion.main
      initial={{ opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
      exit={{ opacity: 0 }}
      transition={{ duration: 0.22, ease: "easeOut" }}
      className="relative z-10 mx-auto max-w-xl px-4"
      style={{
        paddingTop: "calc(var(--safe-top) + 14px)",
        paddingBottom: "calc(var(--safe-bottom) + 112px)",
      }}
    >
      {title && (
        <header className="mb-4 flex items-end justify-between gap-3 px-1">
          <div className="min-w-0">
            <h1 className="text-[30px] leading-tight font-bold tracking-tight">{title}</h1>
            {subtitle && <div className="mt-0.5 text-[14px] text-muted">{subtitle}</div>}
          </div>
          {action}
        </header>
      )}
      {children}
    </motion.main>
  );
}

export function TabBar() {
  const location = useLocation();
  const navigate = useNavigate();
  return (
    <nav
      className="fixed inset-x-0 bottom-0 z-40 flex justify-center px-4"
      style={{ paddingBottom: "calc(var(--safe-bottom) + 10px)" }}
      aria-label="Asosiy bo‘limlar"
    >
      <div className="glass-strong flex w-full max-w-md items-stretch justify-between rounded-[28px] p-1.5">
        {TABS.map(({ path, label, Icon }) => {
          const active = location.pathname === path;
          return (
            <button
              key={path}
              type="button"
              aria-current={active ? "page" : undefined}
              onClick={() => {
                if (active) return;
                haptic.select();
                // Tablar orasida tarix to‘planmaydi — “Orqaga” har doim ichki sahifadan qaytaradi.
                navigate(path, { replace: true });
              }}
              className={cx(
                "relative flex flex-1 flex-col items-center gap-0.5 rounded-[22px] py-1.5 text-[10.5px] font-semibold transition-colors",
                active ? "text-accent" : "text-muted",
              )}
            >
              {active && (
                <motion.span
                  layoutId="tab-pill"
                  className="absolute inset-0 rounded-[22px] bg-soft"
                  transition={{ type: "spring", stiffness: 500, damping: 40 }}
                />
              )}
              <Icon size={23} className="relative" />
              <span className="relative">{label}</span>
            </button>
          );
        })}
      </div>
    </nav>
  );
}
