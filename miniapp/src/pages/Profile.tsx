import { useNavigate } from "react-router-dom";

import { useAchievements, useMe, useStats, useUpdateSettings } from "../api/hooks";
import { formatDate, formatNumber } from "../lib/format";
import { push } from "../lib/notices";
import { haptic } from "../lib/telegram";
import { T } from "../texts";
import { ChevronRight, CoinIcon, MedalIcon, ShieldIcon, TargetIcon } from "../ui/Icons";
import { Page } from "../ui/layout";
import { Card, ProgressBar, SectionTitle, Stat, cx } from "../ui/primitives";

const REMINDER_TIMES = ["07:00", "09:00", "13:00", "19:00", "21:00", "22:00"];

/** Botda boshqa vaqt tanlangan bo‘lsa — u ham ro‘yxatda ko‘rinadi. */
function reminderOptions(current: string | null | undefined): string[] {
  const times = new Set(REMINDER_TIMES);
  if (current) times.add(current.slice(0, 5));
  return ["off", ...[...times].sort()];
}

function Toggle({
  label,
  hint,
  checked,
  onChange,
}: {
  label: string;
  hint: string;
  checked: boolean;
  onChange: (value: boolean) => void;
}) {
  return (
    <label className="flex cursor-pointer items-center gap-3 py-3.5">
      <div className="min-w-0 flex-1">
        <div className="text-[15px] font-semibold">{label}</div>
        <div className="text-[12.5px] leading-snug text-muted">{hint}</div>
      </div>
      <input
        type="checkbox"
        className="peer sr-only"
        checked={checked}
        onChange={(event) => {
          haptic.select();
          onChange(event.target.checked);
        }}
      />
      <span
        aria-hidden="true"
        className={cx(
          "relative h-[30px] w-[50px] shrink-0 rounded-full transition-colors peer-focus-visible:ring-2 peer-focus-visible:ring-[var(--accent)]",
          checked ? "bg-accent" : "bg-hairline",
        )}
      >
        <span
          className={cx(
            "absolute top-[3px] size-6 rounded-full bg-white shadow transition-transform",
            checked ? "translate-x-[23px]" : "translate-x-[3px]",
          )}
        />
      </span>
    </label>
  );
}

export function ProfilePage() {
  const navigate = useNavigate();
  const me = useMe().data!;
  const stats = useStats("all").data;
  const achievements = useAchievements().data;
  const settings = useUpdateSettings();
  const unlocked = achievements?.filter((item) => item.unlocked_at).length ?? 0;

  const save = (body: Parameters<typeof settings.mutate>[0]) =>
    settings.mutate(body, {
      onSuccess: () => push(`✅ ${T.profile.saved}`),
      onError: () => push(T.errorText, "error"),
    });

  const staff = ["moderator", "admin", "superadmin"].includes(me.role);
  const links = [
    { to: "/coins", label: T.profile.coins, value: formatNumber(me.coin_balance), Icon: CoinIcon },
    { to: "/achievements", label: T.profile.achievements, value: `${unlocked}/${achievements?.length ?? 0}`, Icon: MedalIcon },
    { to: "/goals", label: T.profile.goals, value: "", Icon: TargetIcon },
    ...(staff ? [{ to: "/admin", label: T.profile.admin, value: "", Icon: ShieldIcon }] : []),
  ];

  return (
    <Page>
      <Card strong className="p-5 text-center">
        <div className="mx-auto flex size-20 items-center justify-center overflow-hidden rounded-full bg-soft text-[32px] font-bold text-accent">
          {me.photo_url ? <img src={me.photo_url} alt="" className="size-full object-cover" /> : me.name.charAt(0).toUpperCase()}
        </div>
        <h1 className="mt-3 text-[24px] font-bold tracking-tight">
          {me.profile_badge ? `${me.profile_badge} ` : ""}
          {me.name}
        </h1>
        {me.username && <div className="text-[14px] text-muted">@{me.username}</div>}
        <div className="mt-2 inline-flex items-center gap-1.5 rounded-full bg-soft px-3 py-1 text-[13px] font-semibold text-accent">
          {me.level.emoji} {me.level.title} · {me.level.number}-{T.home.level}
        </div>
        <ProgressBar value={me.level.percent_to_next} className="mx-auto mt-4 max-w-[240px]" />
        <div className="mt-1.5 text-[12px] text-muted">{T.profile.memberSince(formatDate(me.member_since, true))}</div>
        {stats && (
          <div className="mt-5 grid grid-cols-3 gap-2 border-t border-[var(--hairline)] pt-4">
            <Stat value={formatNumber(stats.books_finished)} label={T.stats.books} />
            <Stat value={formatNumber(stats.pages)} label={T.stats.pages} />
            <Stat value={formatNumber(stats.streak.best)} label={T.profile.bestStreak} />
          </div>
        )}
      </Card>

      <Card className="mt-3 divide-y divide-[var(--hairline)] px-4">
        {links.map(({ to, label, value, Icon }) => (
          <button key={to} type="button" onClick={() => navigate(to)} className="flex w-full items-center gap-3 py-3.5 text-left">
            <Icon size={22} className="text-accent" />
            <span className="flex-1 text-[15px] font-semibold">{label}</span>
            <span className="text-[14px] text-muted tabular-nums">{value}</span>
            <ChevronRight size={18} className="text-muted" />
          </button>
        ))}
      </Card>

      {(me.interests.length > 0 || me.favorite_categories.length > 0) && (
        <>
          <SectionTitle>{T.profile.interests}</SectionTitle>
          <div className="flex flex-wrap gap-2">
            {me.interests.map((code) => (
              <span key={code} className="glass rounded-full px-3 py-1.5 text-[13px] font-medium">
                {T.interests[code] ?? code}
              </span>
            ))}
            {me.favorite_categories.map((category) => (
              <span key={category.id} className="glass rounded-full px-3 py-1.5 text-[13px] font-medium">
                {category.emoji} {category.name}
              </span>
            ))}
          </div>
        </>
      )}

      <SectionTitle>{T.profile.settings}</SectionTitle>
      <Card className="divide-y divide-[var(--hairline)] px-4">
        <Toggle
          label={T.profile.public}
          hint={T.profile.publicHint}
          checked={me.is_profile_public}
          onChange={(value) => save({ is_profile_public: value })}
        />
        <Toggle
          label={T.profile.leaderboard}
          hint={T.profile.leaderboardHint}
          checked={me.show_in_leaderboard}
          onChange={(value) => save({ show_in_leaderboard: value })}
        />
        <div className="py-3.5">
          <div className="text-[15px] font-semibold">{T.profile.reminder}</div>
          <div className="no-scrollbar -mx-4 mt-2.5 flex gap-2 overflow-x-auto px-4">
            {reminderOptions(me.reminder_time).map((value) => {
              const active = (me.reminder_time ?? "off").slice(0, 5) === value;
              return (
                <button
                  key={value}
                  type="button"
                  onClick={() => !active && save({ reminder_time: value })}
                  className={cx(
                    "shrink-0 rounded-full px-3.5 py-1.5 text-[13px] font-semibold tabular-nums",
                    active ? "bg-accent text-on-accent" : "bg-hairline",
                  )}
                >
                  {value === "off" ? T.profile.reminderOff : value}
                </button>
              );
            })}
          </div>
        </div>
      </Card>
      <p className="mt-3 px-1 text-[12.5px] leading-relaxed text-muted">{T.profile.editInBot}</p>
    </Page>
  );
}
