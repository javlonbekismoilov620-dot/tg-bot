import { motion } from "framer-motion";
import { useState } from "react";
import { useNavigate } from "react-router-dom";

import { useDailyBook, useGoals, useMe, useShelf, useStats, useTasks } from "../api/hooks";
import type { ShelfEntry } from "../api/types";
import { authorsLine, formatNumber } from "../lib/format";
import { goalText } from "../lib/goals";
import { T } from "../texts";
import { BookCover } from "../ui/books";
import { CheckIcon, CoinIcon, FlameIcon, MedalIcon, SparkIcon, TrophyIcon } from "../ui/Icons";
import { Page } from "../ui/layout";
import { LogSheet } from "../ui/LogSheet";
import { Button, Card, ProgressBar, ProgressRing, SectionTitle, Skeleton, cx } from "../ui/primitives";

function greeting(): string {
  const hour = new Date().getHours();
  if (hour >= 5 && hour < 11) return T.greetings.morning;
  if (hour >= 11 && hour < 17) return T.greetings.day;
  if (hour >= 17 && hour < 23) return T.greetings.evening;
  return T.greetings.night;
}

function Hero() {
  const me = useMe().data!;
  const stats = useStats("week").data;
  const level = me.level;
  const remaining = level.next_level_xp !== null ? level.next_level_xp - level.xp : null;
  const streak = stats?.streak;
  return (
    <Card strong className="overflow-hidden p-5">
      <div className="flex items-center gap-4">
        <div className="flex size-14 items-center justify-center rounded-2xl bg-soft text-[30px]" aria-hidden="true">
          {level.emoji}
        </div>
        <div className="min-w-0 flex-1">
          <div className="text-[13px] font-medium text-muted">
            {level.number}-{T.home.level}
          </div>
          <div className="truncate text-[19px] font-bold tracking-tight">{level.title}</div>
        </div>
        <div className="glass flex items-center gap-1.5 rounded-full py-1.5 pr-3 pl-2 text-[15px] font-bold tabular-nums">
          <CoinIcon size={20} className="text-gold" />
          {formatNumber(me.coin_balance)}
        </div>
      </div>
      <ProgressBar value={level.percent_to_next} className="mt-4" />
      <div className="mt-2 flex justify-between text-[12px] text-muted">
        <span>{formatNumber(level.xp)} XP</span>
        <span>{remaining !== null ? T.home.toNext(formatNumber(remaining)) : T.home.maxLevel}</span>
      </div>
      {streak && (
        <div className="mt-4 flex items-center gap-3 rounded-2xl bg-hairline px-3.5 py-2.5">
          <FlameIcon size={22} className={streak.current > 0 ? "text-[#f97316]" : "text-muted"} />
          <div className="flex-1 text-[14px] font-semibold">
            {streak.current > 0 ? T.home.streak(streak.current) : T.home.streakNone}
          </div>
          <span className={cx("text-[12px] font-medium", streak.read_today ? "text-success" : "text-muted")}>
            {streak.read_today ? T.home.readToday : T.home.notReadToday}
          </span>
        </div>
      )}
    </Card>
  );
}

function MainGoal() {
  const navigate = useNavigate();
  const goals = useGoals();
  if (goals.isPending) return <Skeleton className="h-[104px]" />;
  const goal = goals.data?.items[0];
  if (!goal) {
    return (
      <Card className="flex items-center justify-between gap-3 p-4">
        <div>
          <div className="text-[13px] text-muted">{T.home.goal}</div>
          <div className="text-[15px] font-semibold">{T.home.noGoal}</div>
        </div>
        <Button size="sm" onClick={() => navigate("/goals")}>
          {T.home.setGoal}
        </Button>
      </Card>
    );
  }
  return (
    <Card onClick={() => navigate("/goals")} className="flex items-center gap-4 p-4">
      <ProgressRing value={goal.percent}>
        <span className="text-[15px] font-bold tabular-nums">{goal.percent}%</span>
      </ProgressRing>
      <div className="min-w-0">
        <div className="text-[13px] text-muted">{T.home.goal}</div>
        <div className="text-[16px] font-bold tracking-tight">{goalText(goal.period, goal.unit, goal.target)}</div>
        <div className="mt-1 text-[13px] tabular-nums text-muted">
          {formatNumber(goal.current)} / {formatNumber(goal.target)}
        </div>
      </div>
    </Card>
  );
}

function Tasks() {
  const tasks = useTasks();
  if (tasks.isPending) return <Skeleton className="h-44" />;
  const items = tasks.data ?? [];
  const done = items.filter((task) => task.done).length;
  return (
    <>
      <SectionTitle action={<span className="text-[13px] font-semibold text-muted tabular-nums">{done}/{items.length}</span>}>
        {T.home.tasks}
      </SectionTitle>
      <Card className="divide-y divide-[var(--hairline)] px-4">
        {items.map((task) => (
          <div key={task.code} className="flex items-center gap-3 py-3">
            <div
              className={cx(
                "flex size-8 shrink-0 items-center justify-center rounded-full text-[16px]",
                task.done ? "bg-success text-white" : "bg-hairline",
              )}
            >
              {task.done ? <CheckIcon size={18} /> : <span aria-hidden="true">{task.emoji}</span>}
            </div>
            <div className="min-w-0 flex-1">
              <div className={cx("text-[14px] font-medium", task.done && "text-muted line-through")}>{task.title}</div>
              {task.progress && !task.done && <div className="text-[12px] text-muted">{task.progress}</div>}
            </div>
            <span className="text-[13px] font-semibold text-gold tabular-nums">+{task.coins} 🪙</span>
          </div>
        ))}
      </Card>
    </>
  );
}

function ReadingNow() {
  const navigate = useNavigate();
  const shelf = useShelf("reading");
  const [logging, setLogging] = useState<ShelfEntry | null>(null);
  if (shelf.isPending) return <Skeleton className="mt-6 h-28" />;
  const items = shelf.data?.items ?? [];
  return (
    <>
      <SectionTitle>{T.home.reading}</SectionTitle>
      {items.length === 0 ? (
        <Card className="p-4 text-[14px] leading-relaxed text-muted">
          <p>{T.home.readingEmpty}</p>
          <Button size="sm" variant="glass" className="mt-3" onClick={() => navigate("/library", { replace: true })}>
            {T.tabs.library}
          </Button>
        </Card>
      ) : (
        <div className="space-y-2.5">
          {items.slice(0, 3).map((entry) => (
            <Card key={entry.book.id} className="flex items-center gap-3.5 p-3">
              <button type="button" className="flex min-w-0 flex-1 items-center gap-3.5 text-left" onClick={() => navigate(`/book/${entry.book.id}`)}>
                <BookCover book={entry.book} className="w-12" />
                <div className="min-w-0">
                  <div className="truncate text-[15px] font-semibold">{entry.book.title}</div>
                  <div className="truncate text-[13px] text-muted">{authorsLine(entry.book.authors)}</div>
                  {entry.current_page > 0 && (
                    <div className="mt-0.5 text-[12px] font-medium text-link">{T.shelf.page(formatNumber(entry.current_page))}</div>
                  )}
                </div>
              </button>
              <Button size="sm" onClick={() => setLogging(entry)}>
                {T.home.log}
              </Button>
            </Card>
          ))}
        </div>
      )}
      <LogSheet
        open={logging !== null}
        onClose={() => setLogging(null)}
        bookId={logging?.book.id}
        bookTitle={logging?.book.title}
      />
    </>
  );
}

function DailyBook() {
  const navigate = useNavigate();
  const daily = useDailyBook();
  const book = daily.data;
  if (!book) return null;
  return (
    <>
      <SectionTitle>{T.home.dailyBook}</SectionTitle>
      <Card onClick={() => navigate(`/book/${book.id}`)} className="relative flex gap-4 overflow-hidden p-4">
        <BookCover book={book} className="w-[76px]" />
        <div className="min-w-0 self-center">
          <div className="inline-flex items-center gap-1 rounded-full bg-soft px-2.5 py-1 text-[11px] font-bold text-accent">
            <SparkIcon size={14} /> {T.home.dailyBookHint}
          </div>
          <div className="mt-2 line-clamp-2 text-[17px] leading-snug font-bold tracking-tight">{book.title}</div>
          <div className="mt-0.5 truncate text-[13px] text-muted">{authorsLine(book.authors)}</div>
        </div>
      </Card>
    </>
  );
}

const QUICK = [
  { to: "/recommend", label: T.home.quick.recommend, Icon: SparkIcon, tint: "#7c6cff" },
  { to: "/achievements", label: T.home.quick.achievements, Icon: MedalIcon, tint: "#d99a1e" },
  { to: "/leaderboard", label: T.home.quick.leaderboard, Icon: TrophyIcon, tint: "#22b8cf" },
  { to: "/coins", label: T.home.quick.coins, Icon: CoinIcon, tint: "#2fa66a" },
] as const;

export function HomePage() {
  const navigate = useNavigate();
  const me = useMe().data!;
  return (
    <Page>
      <header className="mb-4 px-1">
        <div className="text-[14px] font-medium text-muted">{greeting()},</div>
        <h1 className="truncate text-[28px] leading-tight font-bold tracking-tight">{me.name}</h1>
      </header>
      <Hero />
      <div className="mt-3 grid grid-cols-4 gap-2.5">
        {QUICK.map(({ to, label, Icon, tint }, index) => (
          <motion.button
            key={to}
            type="button"
            initial={{ opacity: 0, y: 8 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.05 * index }}
            whileTap={{ scale: 0.94 }}
            onClick={() => navigate(to)}
            className="glass flex flex-col items-center gap-1.5 rounded-[22px] py-3 text-[11.5px] font-semibold"
          >
            <span
              className="flex size-10 items-center justify-center rounded-2xl"
              style={{ background: `color-mix(in srgb, ${tint} 16%, transparent)`, color: tint }}
            >
              <Icon size={22} />
            </span>
            {label}
          </motion.button>
        ))}
      </div>
      <div className="mt-3">
        <MainGoal />
      </div>
      <ReadingNow />
      <DailyBook />
      <Tasks />
    </Page>
  );
}
