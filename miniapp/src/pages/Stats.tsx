import { useNavigate, useSearchParams } from "react-router-dom";

import { useStats } from "../api/hooks";
import type { Stats, StatsRange } from "../api/types";
import { MONTHS, MONTHS_SHORT, WEEKDAYS_SHORT, formatNumber, parseDate } from "../lib/format";
import { goalText } from "../lib/goals";
import { T } from "../texts";
import { BarChart } from "../ui/BarChart";
import { ErrorState } from "../ui/feedback";
import { FlameIcon } from "../ui/Icons";
import { Page } from "../ui/layout";
import { Card, ProgressBar, SectionTitle, Segmented, Skeleton, Stat } from "../ui/primitives";

const RANGES = (Object.keys(T.stats.ranges) as StatsRange[]).map((value) => ({ value, label: T.stats.ranges[value] }));

function capitalize(text: string): string {
  return text.charAt(0).toUpperCase() + text.slice(1);
}

/** Grafik o‘qi yozuvlari va har ustunning to‘liq nomi (tooltip uchun). */
function chartLabels(stats: Stats): { ticks: string[]; titles: string[] } {
  if (stats.range === "year") {
    return { ticks: [...MONTHS_SHORT], titles: MONTHS.map(capitalize) };
  }
  const start = stats.start ? parseDate(stats.start) : new Date();
  const ticks: string[] = [];
  const titles: string[] = [];
  stats.series.forEach((_, index) => {
    const day = new Date(start);
    day.setDate(start.getDate() + index);
    const date = `${day.getDate()}-${MONTHS[day.getMonth()]}`;
    if (stats.range === "week") {
      const weekday = WEEKDAYS_SHORT[(day.getDay() + 6) % 7] ?? "";
      ticks.push(weekday);
      titles.push(`${weekday}, ${date}`);
    } else {
      const n = day.getDate();
      ticks.push(n === 1 || n % 5 === 0 ? String(n) : "");
      titles.push(date);
    }
  });
  return { ticks, titles };
}

export function StatsPage() {
  const navigate = useNavigate();
  const [params, setParams] = useSearchParams();
  const range = (params.get("range") as StatsRange | null) ?? "week";
  const stats = useStats(range);

  return (
    <Page title={T.stats.title}>
      <Segmented layoutId="stats-range" options={RANGES} value={range} onChange={(value) => setParams({ range: value }, { replace: true })} />
      {stats.isPending ? (
        <div className="mt-4 space-y-3">
          <Skeleton className="h-28" />
          <Skeleton className="h-56" />
        </div>
      ) : stats.isError ? (
        <ErrorState onRetry={() => stats.refetch()} />
      ) : (
        <StatsBody stats={stats.data} onGoals={() => navigate("/goals")} />
      )}
    </Page>
  );
}

function StatsBody({ stats, onGoals }: { stats: Stats; onGoals: () => void }) {
  const { ticks, titles } = chartLabels(stats);
  const hasSeries = stats.range !== "all" && stats.series.length > 0;
  const empty = stats.series.every((value) => value === 0);
  return (
    <>
      <Card className="mt-4 grid grid-cols-4 gap-2 p-4">
        <Stat value={formatNumber(stats.pages)} label={T.stats.pages} />
        <Stat value={formatNumber(stats.minutes)} label={T.stats.minutes} />
        <Stat value={formatNumber(stats.books_finished)} label={T.stats.books} />
        <Stat value={formatNumber(stats.reading_days)} label={T.stats.days} />
      </Card>

      {hasSeries && (
        <Card className="mt-3 p-4">
          {empty ? (
            <p className="py-10 text-center text-[14px] text-muted">{T.stats.chartEmpty}</p>
          ) : (
            <BarChart
              values={stats.series}
              ticks={ticks}
              titles={titles}
              unit={T.stats.pages.toLowerCase()}
              title={T.stats.chartTitle[stats.range as "week" | "month" | "year"]}
            />
          )}
        </Card>
      )}

      <div className="mt-3 grid grid-cols-2 gap-3">
        <Card className="p-4">
          <div className="flex items-center gap-2 text-[13px] text-muted">
            <FlameIcon size={18} className={stats.streak.current ? "text-[#f97316]" : ""} /> {T.stats.streak}
          </div>
          <div className="mt-1 text-[24px] font-bold tabular-nums">{stats.streak.current}</div>
          <div className="text-[12px] text-muted">{T.stats.best(stats.streak.best)}</div>
        </Card>
        <Card className="p-4">
          <div className="text-[13px] text-muted">{T.stats.topCategory}</div>
          <div className="mt-1 line-clamp-2 text-[17px] leading-snug font-bold">{stats.top_category ?? "—"}</div>
        </Card>
      </div>

      {stats.goals.length > 0 && (
        <>
          <SectionTitle>{T.stats.goals}</SectionTitle>
          <Card onClick={onGoals} className="space-y-4 p-4">
            {stats.goals.map((goal) => (
              <div key={`${goal.period}-${goal.unit}`}>
                <div className="mb-1.5 flex justify-between text-[14px]">
                  <span className="font-semibold">{goalText(goal.period, goal.unit, goal.target)}</span>
                  <span className="text-muted tabular-nums">
                    {formatNumber(goal.current)} / {formatNumber(goal.target)}
                  </span>
                </div>
                <ProgressBar value={goal.percent} />
              </div>
            ))}
          </Card>
        </>
      )}
    </>
  );
}
