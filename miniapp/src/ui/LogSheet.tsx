import { useState } from "react";

import { ApiError } from "../api/client";
import { useLogReading } from "../api/hooks";
import { formatNumber } from "../lib/format";
import { push } from "../lib/notices";
import { T } from "../texts";
import { Sheet } from "./feedback";
import { Button } from "./primitives";

const QUICK_PAGES = [5, 10, 20, 30, 50] as const;

export function LogSheet({
  open,
  onClose,
  bookId,
  bookTitle,
}: {
  open: boolean;
  onClose: () => void;
  bookId?: number;
  bookTitle?: string;
}) {
  const [pages, setPages] = useState("");
  const [minutes, setMinutes] = useState("");
  const mutation = useLogReading();
  const pageCount = Number.parseInt(pages, 10);
  const minuteCount = minutes ? Number.parseInt(minutes, 10) : 0;
  const valid =
    Number.isInteger(pageCount) && pageCount >= 1 && pageCount <= 1000 && minuteCount >= 0 && minuteCount <= 600;

  const submit = () => {
    if (!valid) {
      push(T.log.invalid, "error");
      return;
    }
    mutation.mutate(
      { book_id: bookId, pages: pageCount, minutes: minuteCount },
      {
        onSuccess: (result) => {
          push(T.log.done(formatNumber(result.pages_today)), "info");
          setPages("");
          setMinutes("");
          onClose();
        },
        onError: (error) =>
          push(error instanceof ApiError && error.status === 422 ? T.log.invalid : T.errorText, "error"),
      },
    );
  };

  return (
    <Sheet open={open} onClose={onClose} title={bookTitle ? `${T.log.title} · ${bookTitle}` : T.log.title}>
      <label className="block text-[14px] font-medium text-muted" htmlFor="log-pages">
        {T.log.pages}
      </label>
      <input
        id="log-pages"
        inputMode="numeric"
        pattern="[0-9]*"
        value={pages}
        onChange={(event) => setPages(event.target.value.replace(/\D/g, "").slice(0, 4))}
        className="glass mt-2 h-14 w-full rounded-2xl px-4 text-[22px] font-bold tabular-nums outline-none focus:ring-2 focus:ring-[var(--accent)]"
        placeholder="0"
        autoFocus
      />
      <div className="mt-3 flex flex-wrap gap-2">
        {QUICK_PAGES.map((value) => (
          <button
            key={value}
            type="button"
            onClick={() => setPages(String(value))}
            className="glass rounded-full px-3.5 py-1.5 text-[13px] font-semibold"
          >
            +{value}
          </button>
        ))}
      </div>
      <label className="mt-5 block text-[14px] font-medium text-muted" htmlFor="log-minutes">
        {T.log.minutes}
      </label>
      <input
        id="log-minutes"
        inputMode="numeric"
        pattern="[0-9]*"
        value={minutes}
        onChange={(event) => setMinutes(event.target.value.replace(/\D/g, "").slice(0, 3))}
        className="glass mt-2 h-12 w-full rounded-2xl px-4 text-[17px] font-semibold tabular-nums outline-none focus:ring-2 focus:ring-[var(--accent)]"
        placeholder="0"
      />
      <Button className="mt-6 w-full" onClick={submit} loading={mutation.isPending} disabled={!pages}>
        {T.log.submit}
      </Button>
    </Sheet>
  );
}
