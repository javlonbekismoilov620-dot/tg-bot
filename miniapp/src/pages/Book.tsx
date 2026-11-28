import { motion } from "framer-motion";
import { useState } from "react";
import { useNavigate, useParams } from "react-router-dom";

import { ApiError } from "../api/client";
import { useBook, useRemoveFromShelf, useReviews, useUpdateShelf } from "../api/hooks";
import type { BookDetail, ShelfStatus } from "../api/types";
import { formatDate, formatNumber, formatYear } from "../lib/format";
import { push } from "../lib/notices";
import { haptic, openExternal } from "../lib/telegram";
import { SHELF_STATUSES, T } from "../texts";
import { BookCover } from "../ui/books";
import { Centered, ErrorState, Sheet } from "../ui/feedback";
import { ExternalIcon, HeartIcon, PencilIcon, PlusIcon, StarIcon, TrashIcon } from "../ui/Icons";
import { Page } from "../ui/layout";
import { LogSheet } from "../ui/LogSheet";
import { Button, Card, SectionTitle, Skeleton, cx } from "../ui/primitives";

function Stars({ value, onRate }: { value: number | null; onRate?: (n: number) => void }) {
  return (
    <div className="flex gap-1" role={onRate ? "radiogroup" : undefined} aria-label={T.book.rate}>
      {[1, 2, 3, 4, 5].map((n) => {
        const filled = value !== null && n <= value;
        return onRate ? (
          <motion.button
            key={n}
            type="button"
            role="radio"
            aria-checked={value === n}
            aria-label={`${n}`}
            whileTap={{ scale: 0.85 }}
            onClick={() => {
              haptic.select();
              onRate(n);
            }}
            className={cx("p-1", filled ? "text-gold" : "text-muted")}
          >
            <StarIcon size={30} filled={filled} />
          </motion.button>
        ) : (
          <StarIcon key={n} size={14} filled={filled} className={filled ? "text-gold" : "text-muted"} />
        );
      })}
    </div>
  );
}

function ShelfActions({ book }: { book: BookDetail }) {
  const [picking, setPicking] = useState(false);
  const [logging, setLogging] = useState(false);
  const update = useUpdateShelf(book.id);
  const remove = useRemoveFromShelf(book.id);
  const status = (book.my_status ?? null) as ShelfStatus | null;

  const onError = (error: Error) =>
    push(error instanceof ApiError && error.status === 422 ? String(error.detail) : T.errorText, "error");

  const choose = (next: ShelfStatus) => {
    setPicking(false);
    if (next !== status) update.mutate({ status: next }, { onError });
  };

  return (
    <>
      {status === null ? (
        <Button className="w-full" onClick={() => setPicking(true)} loading={update.isPending}>
          <PlusIcon size={20} /> {T.book.addToShelf}
        </Button>
      ) : (
        <div className="flex gap-2">
          <Button variant="glass" className="flex-1" onClick={() => setPicking(true)} loading={update.isPending}>
            {T.shelfEmoji[status]} {T.shelfStatus[status]} <PencilIcon size={16} className="text-muted" />
          </Button>
          <Button
            variant="glass"
            aria-label={T.book.favorite}
            aria-pressed={book.my_favorite}
            onClick={() => update.mutate({ is_favorite: !book.my_favorite }, { onError })}
            className={book.my_favorite ? "text-[#e5484d]" : "text-muted"}
          >
            <HeartIcon size={22} filled={book.my_favorite} />
          </Button>
        </div>
      )}

      {status === "reading" && (
        <Button className="mt-2 w-full" onClick={() => setLogging(true)}>
          {T.book.log}
        </Button>
      )}
      {status === "finished" && (
        <Card className="mt-3 flex items-center justify-between p-3 pl-4">
          <span className="text-[14px] font-semibold">{T.book.rate}</span>
          <Stars value={book.my_rating ?? null} onRate={(rating) => update.mutate({ rating }, { onError })} />
        </Card>
      )}

      <Sheet open={picking} onClose={() => setPicking(false)} title={status ? T.book.changeStatus : T.book.addToShelf}>
        <div className="space-y-2">
          {SHELF_STATUSES.map((option) => (
            <button
              key={option}
              type="button"
              onClick={() => choose(option)}
              className={cx(
                "glass flex w-full items-center gap-3 rounded-2xl px-4 py-3.5 text-left text-[15px] font-semibold",
                option === status && "ring-2 ring-[var(--accent)]",
              )}
            >
              <span aria-hidden="true">{T.shelfEmoji[option]}</span> {T.shelfStatus[option]}
            </button>
          ))}
          {status !== null && (
            <button
              type="button"
              onClick={() => {
                setPicking(false);
                remove.mutate(undefined, { onSuccess: () => push(T.book.removed), onError });
              }}
              className="flex w-full items-center gap-3 rounded-2xl px-4 py-3.5 text-left text-[15px] font-semibold text-danger"
            >
              <TrashIcon size={20} /> {T.book.remove}
            </button>
          )}
        </div>
      </Sheet>
      <LogSheet open={logging} onClose={() => setLogging(false)} bookId={book.id} bookTitle={book.title} />
    </>
  );
}

function Reviews({ bookId }: { bookId: number }) {
  const reviews = useReviews(bookId);
  const page = reviews.data;
  if (!page) return null;
  return (
    <>
      <SectionTitle>{T.book.reviews(formatNumber(page.total))}</SectionTitle>
      {page.items.length === 0 ? (
        <Card className="p-4 text-[14px] text-muted">{T.book.noReviews}</Card>
      ) : (
        <div className="space-y-2.5">
          {page.items.slice(0, 5).map((review) => (
            <Card key={review.id} className="p-4">
              <div className="flex items-center justify-between gap-2">
                <span className="truncate text-[14px] font-semibold">{review.author.name}</span>
                {review.rating !== null && <Stars value={review.rating} />}
              </div>
              <p className="mt-2 text-[14px] leading-relaxed whitespace-pre-line">{review.text}</p>
              <div className="mt-2 flex justify-between text-[12px] text-muted">
                <span>{formatDate(review.created_at, true)}</span>
                <span>{T.book.helpful(formatNumber(review.helpful))}</span>
              </div>
            </Card>
          ))}
        </div>
      )}
    </>
  );
}

export function BookPage() {
  const { id } = useParams();
  const navigate = useNavigate();
  const bookId = Number(id);
  const book = useBook(bookId);
  const [expanded, setExpanded] = useState(false);

  if (book.isPending) {
    return (
      <Page>
        <div className="flex gap-4">
          <Skeleton className="h-[180px] w-[120px]" />
          <div className="flex-1 space-y-2 pt-2">
            <Skeleton className="h-7" />
            <Skeleton className="h-5 w-2/3" />
          </div>
        </div>
        <Skeleton className="mt-6 h-12" />
        <Skeleton className="mt-4 h-40" />
      </Page>
    );
  }
  if (book.isError) {
    if (book.error instanceof ApiError && book.error.status === 404) {
      return <Centered emoji="📕" title={T.notFound} />;
    }
    return <ErrorState onRetry={() => book.refetch()} />;
  }

  const data = book.data;
  const facts = [
    data.publication_year !== null && [T.book.year, formatYear(data.publication_year)],
    data.language && [T.book.language, data.language_name ?? data.language],
    data.page_count && [T.book.pages, formatNumber(data.page_count)],
    data.publisher && [T.book.publisher, data.publisher],
    data.isbn && [T.book.isbn, data.isbn],
  ].filter(Boolean) as [string, string][];

  return (
    <Page>
      <div className="flex gap-4">
        <BookCover book={data} className="w-[124px]" large />
        <div className="min-w-0 pt-1">
          <h1 className="text-[22px] leading-tight font-bold tracking-tight">{data.title}</h1>
          {data.original_title && <div className="mt-1 text-[13px] text-muted italic">{data.original_title}</div>}
          <div className="mt-2 flex flex-wrap gap-x-2 gap-y-1">
            {data.authors.map((author) => (
              <button
                key={author.id}
                type="button"
                onClick={() => navigate(`/author/${author.id}`)}
                className="text-[15px] font-semibold text-link"
              >
                {author.name}
              </button>
            ))}
          </div>
          <div className="mt-3 space-y-1 text-[12.5px] text-muted">
            {(data.rating_count ?? 0) > 0 && data.rating_avg != null && (
              <div className="flex items-center gap-1">
                <StarIcon size={14} filled className="text-gold" />
                {T.book.rating(data.rating_avg.toFixed(1).replace(".", ","), formatNumber(data.rating_count ?? 0))}
              </div>
            )}
            {(data.readers ?? 0) > 0 && <div>📗 {T.book.readers(formatNumber(data.readers ?? 0))}</div>}
            {(data.reading_now ?? 0) > 0 && <div>📖 {T.book.readingNow(formatNumber(data.reading_now ?? 0))}</div>}
            <div>👁 {T.book.viewers(formatNumber(data.viewers))}</div>
          </div>
        </div>
      </div>

      <div className="mt-5">
        <ShelfActions book={data} />
      </div>

      {data.categories.length > 0 && (
        <div className="mt-4 flex flex-wrap gap-2">
          {data.categories.map((category) => (
            <span key={category.id} className="glass rounded-full px-3 py-1.5 text-[12.5px] font-medium">
              {category.emoji} {category.name}
            </span>
          ))}
          {data.tags.map((tag) => (
            <span key={tag} className="rounded-full bg-hairline px-3 py-1.5 text-[12.5px] text-muted">
              #{tag}
            </span>
          ))}
        </div>
      )}

      {data.description && (
        <>
          <SectionTitle>{T.book.description}</SectionTitle>
          <Card className="p-4">
            <p className={cx("text-[15px] leading-relaxed whitespace-pre-line", !expanded && "line-clamp-6")}>
              {data.description}
            </p>
            {data.description.length > 320 && (
              <button type="button" onClick={() => setExpanded(!expanded)} className="mt-2 text-[14px] font-semibold text-link">
                {expanded ? T.close : T.more}
              </button>
            )}
          </Card>
        </>
      )}

      {facts.length > 0 && (
        <Card className="mt-3 divide-y divide-[var(--hairline)] px-4">
          {facts.map(([label, value]) => (
            <div key={label} className="flex justify-between gap-4 py-3 text-[14px]">
              <span className="text-muted">{label}</span>
              <span className="text-right font-medium">{value}</span>
            </div>
          ))}
        </Card>
      )}

      <SectionTitle>{T.book.sources}</SectionTitle>
      {data.sources.length === 0 ? (
        <Card className="p-4 text-[14px] leading-relaxed text-muted">{T.book.noSources}</Card>
      ) : (
        <div className="space-y-2">
          {data.sources.map((source) => (
            <Card key={source.url} onClick={() => openExternal(source.url)} className="flex items-center gap-3 p-4">
              <div className="min-w-0 flex-1">
                <div className="truncate text-[15px] font-semibold">{source.label}</div>
                <div className="text-[12.5px] text-muted">{T.book.sourceKinds[source.kind] ?? source.kind}</div>
              </div>
              <ExternalIcon size={20} className="text-link" />
            </Card>
          ))}
        </div>
      )}

      <Reviews bookId={data.id} />
    </Page>
  );
}
