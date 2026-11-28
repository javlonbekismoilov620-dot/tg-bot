import { useCoins } from "../api/hooks";
import { formatDate, formatNumber } from "../lib/format";
import { T } from "../texts";
import { Empty, ErrorState } from "../ui/feedback";
import { CoinIcon } from "../ui/Icons";
import { Page } from "../ui/layout";
import { Card, SectionTitle, Skeleton, cx } from "../ui/primitives";

export function CoinsPage() {
  const coins = useCoins();
  return (
    <Page title={T.coins.title}>
      {coins.isPending ? (
        <Skeleton className="h-64" />
      ) : coins.isError ? (
        <ErrorState onRetry={() => coins.refetch()} />
      ) : (
        <>
          <Card strong className="flex items-center gap-4 p-5">
            <div className="flex size-14 items-center justify-center rounded-2xl bg-[color-mix(in_srgb,var(--gold)_18%,transparent)] text-gold">
              <CoinIcon size={32} />
            </div>
            <div>
              <div className="text-[13px] text-muted">{T.coins.balance}</div>
              <div className="text-[32px] leading-tight font-bold tracking-tight tabular-nums">
                {formatNumber(coins.data.balance)}
              </div>
            </div>
          </Card>
          <p className="mt-2 px-1 text-[12.5px] text-muted">{T.coins.disclaimer}</p>

          <SectionTitle>{T.coins.history}</SectionTitle>
          {coins.data.transactions.length === 0 ? (
            <Empty emoji="🪙" text={T.coins.empty} />
          ) : (
            <Card className="divide-y divide-[var(--hairline)] px-4">
              {coins.data.transactions.map((tx, index) => (
                <div key={`${tx.created_at}-${index}`} className="flex items-center gap-3 py-3">
                  <div className="min-w-0 flex-1">
                    <div className="truncate text-[14.5px] font-semibold">{tx.label}</div>
                    <div className="text-[12px] text-muted">{formatDate(tx.created_at, true)}</div>
                  </div>
                  <div
                    className={cx(
                      "text-[15px] font-bold tabular-nums",
                      tx.amount >= 0 ? "text-success" : "text-danger",
                    )}
                  >
                    {tx.amount > 0 ? "+" : "−"}
                    {formatNumber(Math.abs(tx.amount))}
                  </div>
                </div>
              ))}
            </Card>
          )}
        </>
      )}
    </Page>
  );
}
