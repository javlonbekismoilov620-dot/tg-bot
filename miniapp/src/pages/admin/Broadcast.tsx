import { useState } from "react";

import { useBroadcastActions, useBroadcasts } from "../../api/admin";
import { formatDate, formatNumber } from "../../lib/format";
import { push } from "../../lib/notices";
import { confirmDialog } from "../../lib/telegram";
import { ErrorState } from "../../ui/feedback";
import { Page } from "../../ui/layout";
import { Button, Card, ProgressBar, SectionTitle, Skeleton } from "../../ui/primitives";
import { Badge, TextArea } from "./form";
import { A, errorText } from "./texts";

const MAX = 4000;

export function BroadcastPage() {
  const broadcasts = useBroadcasts();
  const { create, cancel } = useBroadcastActions();
  const [text, setText] = useState("");
  const audience = broadcasts.data?.audience ?? 0;

  const send = async () => {
    if (!(await confirmDialog(A.broadcast.confirm(formatNumber(audience))))) return;
    create.mutate(text.trim(), {
      onSuccess: () => {
        push(A.saved);
        setText("");
      },
      onError: (error) => push(errorText(error), "error"),
    });
  };

  return (
    <Page title={A.sections.broadcast} subtitle={broadcasts.data ? A.broadcast.audience(formatNumber(audience)) : undefined}>
      <Card className="p-4">
        <TextArea
          value={text}
          onChange={(event) => setText(event.target.value.slice(0, MAX))}
          placeholder={A.broadcast.text}
          className="min-h-40"
        />
        <div className="mt-2 flex items-center justify-between">
          <span className="text-[12px] text-muted tabular-nums">
            {text.length} / {MAX}
          </span>
          <Button onClick={send} loading={create.isPending} disabled={!text.trim() || audience === 0}>
            {A.broadcast.send}
          </Button>
        </div>
      </Card>

      <SectionTitle>{A.broadcast.history}</SectionTitle>
      {broadcasts.isPending ? (
        <Skeleton className="h-32" />
      ) : broadcasts.isError ? (
        <ErrorState onRetry={() => broadcasts.refetch()} />
      ) : (
        <div className="space-y-3">
          {broadcasts.data.items.map((item) => {
            const active = item.status === "pending" || item.status === "sending";
            const done = item.sent + item.failed;
            return (
              <Card key={item.id} className="p-4">
                <div className="flex items-center justify-between gap-2">
                  <Badge tone={item.status === "done" ? "success" : active ? "accent" : "muted"}>
                    {A.broadcast.status[item.status] ?? item.status}
                  </Badge>
                  <span className="text-[12px] text-muted">{formatDate(item.created_at, true)}</span>
                </div>
                <p className="mt-2 line-clamp-4 text-[14px] leading-relaxed whitespace-pre-line">{item.text}</p>
                <ProgressBar value={item.total ? (done / item.total) * 100 : 100} className="mt-3 h-1.5" />
                <div className="mt-1.5 flex items-center justify-between text-[12px] text-muted tabular-nums">
                  <span>
                    {A.broadcast.progress(formatNumber(item.sent), formatNumber(item.failed), formatNumber(item.total))}
                  </span>
                  {active && (
                    <button
                      type="button"
                      className="font-semibold text-danger"
                      onClick={() => cancel.mutate(item.id, { onError: (error) => push(errorText(error), "error") })}
                    >
                      {A.broadcast.cancel}
                    </button>
                  )}
                </div>
              </Card>
            );
          })}
        </div>
      )}
    </Page>
  );
}
