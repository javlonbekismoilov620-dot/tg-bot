import { useState } from "react";

import { ApiError } from "../api/client";
import { useArchiveGoal, useCreateGoal, useGoals } from "../api/hooks";
import { formatNumber } from "../lib/format";
import { goalText } from "../lib/goals";
import { push } from "../lib/notices";
import { T } from "../texts";
import { Empty, ErrorState, Sheet } from "../ui/feedback";
import { CheckIcon, PlusIcon, TrashIcon } from "../ui/Icons";
import { Page } from "../ui/layout";
import { Button, Card, ProgressBar, Segmented, Skeleton } from "../ui/primitives";

type GoalPeriod = "day" | "week" | "month" | "year";
type GoalUnit = "books" | "pages";

const PERIODS: GoalPeriod[] = ["day", "week", "month", "year"];
/** Boshlang‘ich qiymatlar — foydalanuvchi o‘zgartiradi, chegaralarni server tekshiradi. */
const DEFAULTS: Record<string, number> = {
  "day:pages": 20,
  "week:pages": 100,
  "week:books": 1,
  "month:pages": 300,
  "month:books": 2,
  "year:pages": 3000,
  "year:books": 12,
};

function goalError(error: Error): string {
  if (!(error instanceof ApiError) || error.status !== 422) return T.errorText;
  const detail = String(error.detail ?? "");
  if (detail.includes("too many")) return T.goals.tooMany;
  const range = detail.match(/\[(\d+), (\d+)\]/);
  if (range) return `${T.goals.target}: ${formatNumber(Number(range[1]))}–${formatNumber(Number(range[2]))}.`;
  return T.goals.invalid;
}

function NewGoalSheet({ open, onClose }: { open: boolean; onClose: () => void }) {
  const [period, setPeriod] = useState<GoalPeriod>("week");
  const [unit, setUnit] = useState<GoalUnit>("pages");
  const [target, setTarget] = useState(String(DEFAULTS["week:pages"]));
  const create = useCreateGoal();
  // Kunlik marra faqat sahifalarda (bot bilan bir xil qoida).
  const units: GoalUnit[] = period === "day" ? ["pages"] : ["pages", "books"];

  const choose = (nextPeriod: GoalPeriod, nextUnit: GoalUnit) => {
    const fixedUnit = nextPeriod === "day" ? "pages" : nextUnit;
    setPeriod(nextPeriod);
    setUnit(fixedUnit);
    setTarget(String(DEFAULTS[`${nextPeriod}:${fixedUnit}`] ?? 1));
  };

  const submit = () =>
    create.mutate(
      { period, unit, target: Number(target) },
      {
        onSuccess: () => {
          push(`🎯 ${goalText(period, unit, Number(target))}`);
          onClose();
        },
        onError: (error) => push(goalError(error), "error"),
      },
    );

  return (
    <Sheet open={open} onClose={onClose} title={T.goals.add}>
      <Segmented
        layoutId="goal-period"
        value={period}
        onChange={(value) => choose(value, unit)}
        options={PERIODS.map((value) => ({ value, label: T.goals.periods[value] ?? value }))}
      />
      <div className="mt-3">
        <Segmented
          layoutId="goal-unit"
          value={unit}
          onChange={(value) => choose(period, value)}
          options={units.map((value) => ({ value, label: T.goals.units[value] ?? value }))}
        />
      </div>
      <label className="mt-5 block text-[14px] font-medium text-muted" htmlFor="goal-target">
        {T.goals.target}
      </label>
      <input
        id="goal-target"
        inputMode="numeric"
        pattern="[0-9]*"
        value={target}
        onChange={(event) => setTarget(event.target.value.replace(/\D/g, "").slice(0, 6))}
        className="glass mt-2 h-14 w-full rounded-2xl px-4 text-[22px] font-bold tabular-nums outline-none focus:ring-2 focus:ring-[var(--accent)]"
      />
      <p className="mt-2 px-1 text-[14px] text-muted">{target ? goalText(period, unit, Number(target)) : ""}</p>
      <Button className="mt-5 w-full" onClick={submit} loading={create.isPending} disabled={!target}>
        {T.save}
      </Button>
    </Sheet>
  );
}

export function GoalsPage() {
  const goals = useGoals();
  const archive = useArchiveGoal();
  const [adding, setAdding] = useState(false);

  return (
    <Page
      title={T.goals.title}
      subtitle={goals.data ? T.goals.completed(goals.data.completed_total) : undefined}
      action={
        <Button size="sm" onClick={() => setAdding(true)} aria-label={T.goals.add}>
          <PlusIcon size={18} /> {T.goals.add}
        </Button>
      }
    >
      {goals.isPending ? (
        <Skeleton className="h-40" />
      ) : goals.isError ? (
        <ErrorState onRetry={() => goals.refetch()} />
      ) : goals.data.items.length === 0 ? (
        <Empty emoji="🎯" text={T.goals.empty} />
      ) : (
        <div className="space-y-3">
          {goals.data.items.map((goal) => (
            <Card key={goal.id} className="p-4">
              <div className="flex items-start justify-between gap-3">
                <div>
                  <div className="text-[12px] font-semibold tracking-wide text-muted uppercase">
                    {T.goals.periods[goal.period]}
                  </div>
                  <div className="mt-0.5 text-[17px] font-bold tracking-tight">
                    {goalText(goal.period, goal.unit, goal.target)}
                  </div>
                </div>
                <button
                  type="button"
                  aria-label={T.goals.archive}
                  onClick={() => archive.mutate(goal.id)}
                  className="rounded-xl p-2 text-muted active:bg-hairline"
                >
                  <TrashIcon size={20} />
                </button>
              </div>
              <ProgressBar value={goal.percent} className="mt-3" />
              <div className="mt-2 flex justify-between text-[13px] tabular-nums">
                <span className="text-muted">
                  {formatNumber(goal.current)} / {formatNumber(goal.target)}
                </span>
                {goal.done ? (
                  <span className="flex items-center gap-1 font-semibold text-success">
                    <CheckIcon size={16} /> {T.goals.done}
                  </span>
                ) : (
                  <span className="font-semibold">{goal.percent}%</span>
                )}
              </div>
            </Card>
          ))}
        </div>
      )}
      <NewGoalSheet open={adding} onClose={() => setAdding(false)} />
    </Page>
  );
}
