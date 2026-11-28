import { motion } from "framer-motion";

import { useAchievements } from "../api/hooks";
import { formatDate, formatNumber } from "../lib/format";
import { T } from "../texts";
import { ErrorState } from "../ui/feedback";
import { Page } from "../ui/layout";
import { Card, ProgressBar, Skeleton, cx } from "../ui/primitives";

const TIER_GLOW: Record<string, string> = {
  bronze: "#c27c4a",
  silver: "#9aa4b2",
  gold: "#d99a1e",
  diamond: "#38bdf8",
};

export function AchievementsPage() {
  const achievements = useAchievements();
  const items = achievements.data ?? [];
  const unlocked = items.filter((item) => item.unlocked_at).length;

  return (
    <Page title={T.achievements.title} subtitle={achievements.data && T.achievements.unlocked(unlocked, items.length)}>
      {achievements.isPending ? (
        <div className="grid grid-cols-2 gap-3">
          {Array.from({ length: 6 }, (_, i) => (
            <Skeleton key={i} className="h-40" />
          ))}
        </div>
      ) : achievements.isError ? (
        <ErrorState onRetry={() => achievements.refetch()} />
      ) : (
        <div className="grid grid-cols-2 gap-3">
          {items.map((item, index) => {
            const done = Boolean(item.unlocked_at);
            const glow = TIER_GLOW[item.tier] ?? "var(--accent)";
            const percent = Math.min(100, (item.progress / Math.max(item.threshold, 1)) * 100);
            return (
              <motion.div
                key={item.code}
                initial={{ opacity: 0, scale: 0.96 }}
                animate={{ opacity: 1, scale: 1 }}
                transition={{ delay: index * 0.03 }}
              >
                <Card className="flex h-full flex-col p-4">
                  <div
                    className={cx(
                      "flex size-14 items-center justify-center rounded-2xl text-[30px]",
                      !done && "grayscale opacity-60",
                    )}
                    style={{
                      background: `color-mix(in srgb, ${glow} ${done ? 22 : 10}%, transparent)`,
                      boxShadow: done ? `0 0 24px -6px ${glow}` : undefined,
                    }}
                    aria-hidden="true"
                  >
                    {item.emoji}
                  </div>
                  <div className="mt-3 text-[15px] leading-snug font-bold">{item.title}</div>
                  <div className="mt-1 flex-1 text-[12.5px] leading-snug text-muted">{item.description}</div>
                  <div className="mt-3 text-[11px] font-semibold tracking-wide uppercase" style={{ color: glow }}>
                    {T.achievements.tiers[item.tier] ?? item.tier}
                  </div>
                  {done ? (
                    <div className="mt-1 text-[12px] text-success">
                      {T.achievements.on(formatDate(item.unlocked_at ?? "", true))}
                    </div>
                  ) : (
                    <>
                      <ProgressBar value={percent} className="mt-2 h-1.5" />
                      <div className="mt-1 text-[11.5px] tabular-nums text-muted">
                        {formatNumber(Math.min(item.progress, item.threshold))} / {formatNumber(item.threshold)}
                      </div>
                    </>
                  )}
                </Card>
              </motion.div>
            );
          })}
        </div>
      )}
    </Page>
  );
}
