import { useEffect, useRef, useState } from "react";
import { useNavigate, useParams, useSearchParams } from "react-router-dom";

import { useAdminUser, useAdminUsers, useUserAction } from "../../api/admin";
import { formatDate, formatNumber } from "../../lib/format";
import { push } from "../../lib/notices";
import { confirmDialog } from "../../lib/telegram";
import { Empty, ErrorState } from "../../ui/feedback";
import { SearchIcon } from "../../ui/Icons";
import { Page } from "../../ui/layout";
import { Button, Card, SectionTitle, Skeleton, cx } from "../../ui/primitives";
import { Badge, Field, Input, Pager, Select } from "./form";
import { A, errorText } from "./texts";

function roleTone(role: string) {
  return role === "user" ? "muted" : role === "moderator" ? "accent" : "danger";
}

export function AdminUsersPage() {
  const navigate = useNavigate();
  const [params, setParams] = useSearchParams();
  const q = params.get("q") ?? "";
  const page = Number(params.get("page") ?? 0);
  const [text, setText] = useState(q);
  const users = useAdminUsers(q, page);

  useEffect(() => {
    const timer = window.setTimeout(() => {
      if (text.trim() !== q) setParams(text.trim() ? { q: text.trim() } : {}, { replace: true });
    }, 350);
    return () => window.clearTimeout(timer);
  }, [text, q, setParams]);

  return (
    <Page title={A.sections.users} subtitle={users.data ? formatNumber(users.data.total) : undefined}>
      <label className="glass flex h-11 items-center gap-2.5 rounded-2xl px-4">
        <SearchIcon size={18} className="text-muted" />
        <input
          type="search"
          value={text}
          onChange={(event) => setText(event.target.value)}
          placeholder="Ism, @username yoki Telegram ID"
          className="h-full w-full bg-transparent text-[15px] outline-none placeholder:text-muted"
        />
      </label>
      <div className="mt-3">
        {users.isPending ? (
          <Skeleton className="h-80" />
        ) : users.isError ? (
          <ErrorState onRetry={() => users.refetch()} />
        ) : users.data.items.length === 0 ? (
          <Empty emoji="👥" text={A.empty} />
        ) : (
          <Card className="divide-y divide-[var(--hairline)] px-4">
            {users.data.items.map((user) => (
              <button
                key={user.id}
                type="button"
                onClick={() => navigate(String(user.id))}
                className="flex w-full items-center gap-3 py-3 text-left"
              >
                <div className="flex size-9 shrink-0 items-center justify-center rounded-full bg-hairline font-bold">
                  {user.name.charAt(0).toUpperCase()}
                </div>
                <div className="min-w-0 flex-1">
                  <div className="truncate text-[15px] font-semibold">{user.name}</div>
                  <div className="truncate text-[12.5px] text-muted">
                    {user.username ? `@${user.username} · ` : ""}
                    {user.telegram_id}
                  </div>
                </div>
                <div className="flex flex-col items-end gap-1">
                  {user.role !== "user" && <Badge tone={roleTone(user.role)}>{A.roles[user.role]}</Badge>}
                  {user.is_blocked && <Badge tone="danger">{A.users.blocked}</Badge>}
                  {!user.is_onboarded && <Badge>{A.users.notOnboarded}</Badge>}
                </div>
              </button>
            ))}
          </Card>
        )}
        {users.data && (
          <Pager
            page={users.data.page}
            pages={users.data.pages}
            onPage={(next) => setParams({ ...(q ? { q } : {}), page: String(next) }, { replace: true })}
          />
        )}
      </div>
    </Page>
  );
}

function newKey(): string {
  return typeof crypto.randomUUID === "function" ? crypto.randomUUID() : `${Date.now()}-${Math.random()}`;
}

export function AdminUserPage({ canGrantRoles }: { canGrantRoles: boolean }) {
  const { id } = useParams();
  const userId = Number(id);
  const user = useAdminUser(userId);
  const action = useUserAction(userId);
  const [reason, setReason] = useState("");
  const [amount, setAmount] = useState("");
  const [note, setNote] = useState("");
  // Bitta tuzatish — bitta kalit: so‘rov qayta yuborilsa ham tanga ikki marta o‘zgarmaydi.
  const coinKey = useRef(newKey());

  if (user.isPending) return <Page><Skeleton className="h-96" /></Page>;
  if (user.isError) return <ErrorState onRetry={() => user.refetch()} />;
  const u = user.data;

  const run = (payload: Parameters<typeof action.mutate>[0], onDone?: () => void) =>
    action.mutate(payload, {
      onSuccess: () => {
        push(A.saved);
        onDone?.();
      },
      onError: (error) => push(errorText(error), "error"),
    });

  const adjust = async () => {
    const value = Number.parseInt(amount, 10);
    if (!Number.isFinite(value) || value === 0 || note.trim().length < 3) {
      push("Miqdor va izohni to‘ldiring.", "error");
      return;
    }
    if (!(await confirmDialog(`${value > 0 ? "+" : ""}${value} tanga — ${u.name}. Tasdiqlaysizmi?`))) return;
    run({ kind: "coins", amount: value, note: note.trim(), key: coinKey.current }, () => {
      setAmount("");
      setNote("");
      coinKey.current = newKey();
    });
  };

  return (
    <Page title={u.name} subtitle={u.username ? `@${u.username}` : undefined}>
      <Card className="grid grid-cols-2 gap-3 p-4 text-[14px]">
        <div>
          <div className="text-muted">{A.users.telegramId}</div>
          <div className="font-semibold tabular-nums">{u.telegram_id}</div>
        </div>
        <div>
          <div className="text-muted">{A.users.role}</div>
          <Badge tone={roleTone(u.role)}>{A.roles[u.role] ?? u.role}</Badge>
        </div>
        <div>
          <div className="text-muted">{A.users.balance}</div>
          <div className="font-semibold tabular-nums">{formatNumber(u.coin_balance)} 🪙</div>
        </div>
        <div>
          <div className="text-muted">{A.users.finished}</div>
          <div className="font-semibold tabular-nums">{formatNumber(u.books_finished)}</div>
        </div>
        <div>
          <div className="text-muted">XP</div>
          <div className="font-semibold tabular-nums">{formatNumber(u.xp)}</div>
        </div>
        <div>
          <div className="text-muted">{A.users.joined}</div>
          <div className="font-semibold">{formatDate(u.created_at, true)}</div>
        </div>
        <div className="col-span-2 flex flex-wrap gap-1.5">
          {u.is_blocked && <Badge tone="danger">{A.users.blocked}: {u.blocked_reason}</Badge>}
          {u.bot_blocked && <Badge>{A.users.botBlocked}</Badge>}
          {!u.is_onboarded && <Badge>{A.users.notOnboarded}</Badge>}
        </div>
      </Card>

      <SectionTitle>{u.is_blocked ? A.users.unblock : A.users.block}</SectionTitle>
      <Card className="space-y-3 p-4">
        {u.is_blocked ? (
          <Button variant="glass" className="w-full" loading={action.isPending} onClick={() => run({ kind: "unblock" })}>
            {A.users.unblock}
          </Button>
        ) : (
          <>
            <Field label={A.users.blockReason}>
              <Input value={reason} onChange={(e) => setReason(e.target.value)} maxLength={500} />
            </Field>
            <Button
              variant="danger"
              className="w-full"
              disabled={reason.trim().length < 3}
              loading={action.isPending}
              onClick={async () => {
                if (await confirmDialog(`${u.name} — ${A.users.block.toLowerCase()}?`)) {
                  run({ kind: "block", reason: reason.trim() }, () => setReason(""));
                }
              }}
            >
              {A.users.block}
            </Button>
          </>
        )}
      </Card>

      <SectionTitle>{A.users.role}</SectionTitle>
      <Card className="p-4">
        {canGrantRoles ? (
          <Select
            value={u.role}
            onChange={(role) => run({ kind: "role", role })}
            options={["user", "moderator", "admin"].map((value) => ({ value, label: A.roles[value] ?? value }))}
          />
        ) : (
          <p className="text-[13px] text-muted">{A.users.roleHint}</p>
        )}
      </Card>

      <SectionTitle>{A.users.coins}</SectionTitle>
      <Card className="space-y-3 p-4">
        <Field label={A.users.amount}>
          <Input inputMode="numeric" value={amount} onChange={(e) => setAmount(e.target.value.replace(/[^\d-]/g, "").slice(0, 6))} />
        </Field>
        <Field label={A.users.note}>
          <Input value={note} onChange={(e) => setNote(e.target.value)} maxLength={255} />
        </Field>
        <Button className="w-full" onClick={adjust} loading={action.isPending}>
          {A.users.apply}
        </Button>
      </Card>

      {u.transactions.length > 0 && (
        <>
          <SectionTitle>{A.users.transactions}</SectionTitle>
          <Card className="divide-y divide-[var(--hairline)] px-4">
            {u.transactions.map((tx, index) => (
              <div key={index} className="flex items-center justify-between gap-3 py-2.5 text-[13.5px]">
                <div className="min-w-0">
                  <div className="truncate font-medium">{tx.description ?? tx.reason}</div>
                  <div className="text-[12px] text-muted">{formatDate(tx.created_at, true)}</div>
                </div>
                <span className={cx("font-bold tabular-nums", tx.amount >= 0 ? "text-success" : "text-danger")}>
                  {tx.amount > 0 ? "+" : "−"}
                  {formatNumber(Math.abs(tx.amount))}
                </span>
              </div>
            ))}
          </Card>
        </>
      )}

      {u.history.length > 0 && (
        <>
          <SectionTitle>{A.users.history}</SectionTitle>
          <Card className="divide-y divide-[var(--hairline)] px-4">
            {u.history.map((row) => (
              <div key={row.id} className="flex justify-between gap-3 py-2.5 text-[13.5px]">
                <span className="font-medium">{A.audit.actions[row.action] ?? row.action}</span>
                <span className="text-muted">{formatDate(row.created_at, true)}</span>
              </div>
            ))}
          </Card>
        </>
      )}
    </Page>
  );
}
