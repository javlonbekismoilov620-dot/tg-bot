import { useState } from "react";

import { useAudit } from "../../api/admin";
import { formatDate } from "../../lib/format";
import { ErrorState } from "../../ui/feedback";
import { Page } from "../../ui/layout";
import { Card, Skeleton } from "../../ui/primitives";
import { Pager } from "./form";
import { A } from "./texts";

function summary(meta: Record<string, unknown>): string {
  return Object.entries(meta)
    .filter(([, value]) => value !== null && value !== "" && typeof value !== "object")
    .slice(0, 3)
    .map(([key, value]) => `${key}: ${String(value)}`)
    .join(" · ");
}

export function AuditPage() {
  const [page, setPage] = useState(0);
  const audit = useAudit(page);
  return (
    <Page title={A.sections.audit} subtitle={audit.data ? String(audit.data.total) : undefined}>
      {audit.isPending ? (
        <Skeleton className="h-96" />
      ) : audit.isError ? (
        <ErrorState onRetry={() => audit.refetch()} />
      ) : (
        <Card className="divide-y divide-[var(--hairline)] px-4">
          {audit.data.items.map((row) => (
            <div key={row.id} className="py-3">
              <div className="flex items-baseline justify-between gap-3">
                <span className="text-[14px] font-semibold">{A.audit.actions[row.action] ?? row.action}</span>
                <span className="shrink-0 text-[12px] text-muted">{formatDate(row.created_at, true)}</span>
              </div>
              <div className="mt-0.5 text-[12.5px] text-muted">
                👤 {row.actor ?? A.audit.system}
                {row.target_type ? ` → ${row.target_type} #${row.target_id}` : ""}
              </div>
              {summary(row.meta) && <div className="mt-0.5 truncate text-[12px] text-muted">{summary(row.meta)}</div>}
            </div>
          ))}
        </Card>
      )}
      {audit.data && <Pager page={audit.data.page} pages={audit.data.pages} onPage={setPage} />}
    </Page>
  );
}
