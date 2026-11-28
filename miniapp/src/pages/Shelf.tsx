import { useNavigate, useSearchParams } from "react-router-dom";

import { useShelf } from "../api/hooks";
import type { ShelfEntry, ShelfSection } from "../api/types";
import { formatDate, formatNumber } from "../lib/format";
import { SHELF_SECTIONS, T } from "../texts";
import { BookRow } from "../ui/books";
import { Empty, ErrorState } from "../ui/feedback";
import { Page } from "../ui/layout";
import { Button, Card, Chips, Skeleton } from "../ui/primitives";

function meta(entry: ShelfEntry, section: ShelfSection): string | undefined {
  if (section === "reading" && entry.current_page > 0) return T.shelf.page(formatNumber(entry.current_page));
  if (section === "finished" && entry.finished_at) {
    const stars = entry.rating ? ` · ${"★".repeat(entry.rating)}` : "";
    return T.shelf.finishedOn(formatDate(entry.finished_at, true)) + stars;
  }
  return undefined;
}

export function ShelfPage() {
  const navigate = useNavigate();
  const [params, setParams] = useSearchParams();
  const section = (params.get("section") as ShelfSection | null) ?? "reading";
  const shelf = useShelf(section);
  const counts = (shelf.data?.counts ?? {}) as Record<string, number>;

  return (
    <Page title={T.shelf.title}>
      <Chips
        value={section}
        onChange={(value) => setParams({ section: value }, { replace: true })}
        options={SHELF_SECTIONS.map((value) => ({
          value,
          label: `${T.shelfEmoji[value]} ${T.shelfStatus[value]}${counts[value] ? ` · ${counts[value]}` : ""}`,
        }))}
      />
      <div className="mt-4">
        {shelf.isPending ? (
          <div className="space-y-2">
            {Array.from({ length: 4 }, (_, i) => (
              <Skeleton key={i} className="h-[92px]" />
            ))}
          </div>
        ) : shelf.isError ? (
          <ErrorState onRetry={() => shelf.refetch()} />
        ) : shelf.data.items.length === 0 ? (
          <Empty
            emoji={T.shelfEmoji[section]}
            text={T.shelf.empty}
            action={
              <Button size="sm" variant="glass" onClick={() => navigate("/library", { replace: true })}>
                {T.shelf.toLibrary}
              </Button>
            }
          />
        ) : (
          <Card className="p-1.5">
            {shelf.data.items.map((entry) => (
              <BookRow
                key={entry.book.id}
                book={entry.book}
                meta={meta(entry, section)}
                onClick={() => navigate(`/book/${entry.book.id}`)}
              />
            ))}
          </Card>
        )}
      </div>
    </Page>
  );
}
