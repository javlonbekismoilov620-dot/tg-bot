import { useSearchParams } from "react-router-dom";

import { useLeaderboard, useMe } from "../api/hooks";
import type { LeaderRow, Metric, Period } from "../api/types";
import { formatNumber } from "../lib/format";
import { T } from "../texts";
import { Empty, ErrorState } from "../ui/feedback";
import { Page } from "../ui/layout";
import { Card, Chips, Segmented, Skeleton, cx } from "../ui/primitives";

const MEDALS: Record<number, string> = { 1: "🥇", 2: "🥈", 3: "🥉" };
const METRICS = (Object.keys(T.leaderboard.metrics) as Metric[]).map((value) => ({
  value,
  label: T.leaderboard.metrics[value],
}));
const PERIODS = (Object.keys(T.leaderboard.periods) as Period[]).map((value) => ({
  value,
  label: T.leaderboard.periods[value],
}));

function Row({ row, metric, mine }: { row: LeaderRow; metric: Metric; mine?: boolean }) {
  return (
    <div className={cx("flex items-center gap-3 px-4 py-3", mine && "bg-soft")}>
      <div className="w-8 text-center text-[17px] font-bold tabular-nums">{MEDALS[row.rank] ?? row.rank}</div>
      <div
        className="flex size-9 shrink-0 items-center justify-center rounded-full bg-hairline text-[15px] font-bold"
        aria-hidden="true"
      >
        {row.reader.name.charAt(0).toUpperCase()}
      </div>
      <div className="min-w-0 flex-1 truncate text-[15px] font-semibold">{row.reader.name}</div>
      <div className="text-[14px] font-bold tabular-nums">
        {formatNumber(row.value)} <span className="font-normal text-muted">{T.leaderboard.units[metric]}</span>
      </div>
    </div>
  );
}

export function LeaderboardPage() {
  const [params, setParams] = useSearchParams();
  const metric = (params.get("metric") as Metric | null) ?? "pages";
  const period = (params.get("period") as Period | null) ?? "week";
  const board = useLeaderboard(metric, period);
  const me = useMe().data;

  const set = (key: string, value: string) => {
    const next = new URLSearchParams(params);
    next.set(key, value);
    setParams(next, { replace: true });
  };

  return (
    <Page title={T.leaderboard.title} subtitle={T.leaderboard.privacy}>
      <Chips value={metric} onChange={(value) => set("metric", value)} options={METRICS} />
      <div className="mt-3">
        <Segmented layoutId="lb-period" value={period} onChange={(value) => set("period", value)} options={PERIODS} />
      </div>
      <div className="mt-4">
        {board.isPending ? (
          <Skeleton className="h-80" />
        ) : board.isError ? (
          <ErrorState onRetry={() => board.refetch()} />
        ) : board.data.rows.length === 0 ? (
          <Empty emoji="🏁" text={T.leaderboard.empty} />
        ) : (
          <Card className="divide-y divide-[var(--hairline)] overflow-hidden">
            {board.data.rows.map((row) => (
              <Row key={row.reader.id} row={row} metric={metric} mine={row.reader.id === me?.id} />
            ))}
          </Card>
        )}
      </div>
      {board.data && (
        <Card className="mt-3 overflow-hidden">
          {me && !me.show_in_leaderboard ? (
            <p className="p-4 text-[14px] text-muted">{T.leaderboard.hidden}</p>
          ) : board.data.me ? (
            <>
              <div className="px-4 pt-3 text-[12px] font-semibold tracking-wide text-muted uppercase">{T.leaderboard.me}</div>
              <Row row={board.data.me} metric={metric} mine />
            </>
          ) : (
            <p className="p-4 text-[14px] text-muted">{T.leaderboard.meNone}</p>
          )}
        </Card>
      )}
    </Page>
  );
}
