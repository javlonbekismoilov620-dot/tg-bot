import { useModerate, useReports } from "../../api/admin";
import { push } from "../../lib/notices";
import { confirmDialog } from "../../lib/telegram";
import { Empty, ErrorState } from "../../ui/feedback";
import { Page } from "../../ui/layout";
import { Button, Card, Skeleton } from "../../ui/primitives";
import { Badge } from "./form";
import { A, errorText } from "./texts";

export function ReportsPage() {
  const reports = useReports();
  const moderate = useModerate();

  const decide = async (reviewId: number, decision: "keep" | "hide" | "ban") => {
    if (decision === "ban" && !(await confirmDialog(A.reports.banConfirm))) return;
    moderate.mutate(
      { reviewId, decision },
      { onSuccess: () => push(A.saved), onError: (error) => push(errorText(error), "error") },
    );
  };

  return (
    <Page title={A.sections.reports} subtitle={reports.data ? A.reports.count(reports.data.open_total) : undefined}>
      {reports.isPending ? (
        <Skeleton className="h-64" />
      ) : reports.isError ? (
        <ErrorState onRetry={() => reports.refetch()} />
      ) : reports.data.items.length === 0 ? (
        <Empty emoji="🛡" text={A.reports.empty} />
      ) : (
        <div className="space-y-3">
          {reports.data.items.map((item) => (
            <Card key={item.review_id} className="p-4">
              <div className="flex items-start justify-between gap-2">
                <div className="min-w-0">
                  <div className="truncate text-[15px] font-bold">📖 {item.book.name}</div>
                  <div className="text-[13px] text-muted">👤 {item.author.name}</div>
                </div>
                <Badge tone="danger">{A.reports.count(item.reports)}</Badge>
              </div>
              <div className="mt-2 flex flex-wrap gap-1.5">
                {item.reasons.map((reason) => (
                  <Badge key={reason}>{A.reports.reasons[reason] ?? reason}</Badge>
                ))}
              </div>
              <blockquote className="mt-3 rounded-xl bg-hairline px-3 py-2.5 text-[14px] leading-relaxed whitespace-pre-line">
                {item.text}
              </blockquote>
              <div className="mt-3 grid grid-cols-3 gap-2">
                <Button size="sm" variant="glass" onClick={() => decide(item.review_id, "keep")} disabled={moderate.isPending}>
                  {A.reports.keep}
                </Button>
                <Button size="sm" variant="glass" onClick={() => decide(item.review_id, "hide")} disabled={moderate.isPending}>
                  {A.reports.hide}
                </Button>
                <Button size="sm" variant="danger" onClick={() => decide(item.review_id, "ban")} disabled={moderate.isPending}>
                  {A.reports.ban}
                </Button>
              </div>
            </Card>
          ))}
        </div>
      )}
    </Page>
  );
}
