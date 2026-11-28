import { useInfiniteQuery } from "@tanstack/react-query";
import { useEffect, useState } from "react";
import { useNavigate, useSearchParams } from "react-router-dom";

import { api, query } from "../api/client";
import { useCategories } from "../api/hooks";
import type { BookPage, BookSort } from "../api/types";
import { formatNumber } from "../lib/format";
import { T } from "../texts";
import { BookRow } from "../ui/books";
import { Empty, ErrorState } from "../ui/feedback";
import { SearchIcon } from "../ui/Icons";
import { Page } from "../ui/layout";
import { Button, Card, Chips, Skeleton } from "../ui/primitives";

const SORTS = Object.entries(T.library.sorts).map(([value, label]) => ({ value: value as BookSort, label }));

function useDebounced<T>(value: T, delay: number): T {
  const [debounced, setDebounced] = useState(value);
  useEffect(() => {
    const timer = window.setTimeout(() => setDebounced(value), delay);
    return () => window.clearTimeout(timer);
  }, [value, delay]);
  return debounced;
}

export function LibraryPage() {
  const navigate = useNavigate();
  // Holat URL’da — kitobdan “Orqaga” qaytganda qidiruv va filtrlar saqlanib qoladi.
  const [params, setParams] = useSearchParams();
  const [text, setText] = useState(params.get("q") ?? "");
  const q = useDebounced(text.trim(), 350);
  const category = Number(params.get("category") ?? 0);
  const sort = (params.get("sort") as BookSort | null) ?? "new";
  const categories = useCategories();

  useEffect(() => {
    const next = new URLSearchParams(params);
    if (q) next.set("q", q);
    else next.delete("q");
    if (next.toString() !== params.toString()) setParams(next, { replace: true });
  }, [q, params, setParams]);

  const update = (key: string, value: string | number) => {
    const next = new URLSearchParams(params);
    if (value) next.set(key, String(value));
    else next.delete(key);
    setParams(next, { replace: true });
  };

  const books = useInfiniteQuery({
    queryKey: ["books", { q, category, sort }],
    queryFn: ({ pageParam, signal }) =>
      api<BookPage>(
        `/books${query({ q: q.length >= 2 ? q : undefined, category: category || undefined, sort, page: pageParam, page_size: 20 })}`,
        { signal },
      ),
    initialPageParam: 0,
    getNextPageParam: (last) => (last.page + 1 < last.pages ? last.page + 1 : undefined),
  });

  const items = books.data?.pages.flatMap((page) => page.items) ?? [];
  const total = books.data?.pages[0]?.total ?? 0;

  return (
    <Page title={T.library.title}>
      <label className="glass flex h-12 items-center gap-2.5 rounded-2xl px-4">
        <SearchIcon size={20} className="shrink-0 text-muted" />
        <input
          type="search"
          value={text}
          onChange={(event) => setText(event.target.value.slice(0, 100))}
          placeholder={T.library.search}
          enterKeyHint="search"
          className="h-full w-full bg-transparent text-[16px] outline-none placeholder:text-muted"
          aria-label={T.library.search}
        />
      </label>

      <div className="mt-4">
        <Chips
          value={category}
          onChange={(value) => update("category", value)}
          options={[
            { value: 0, label: T.all },
            ...(categories.data ?? []).map((c) => ({ value: c.id, label: `${c.emoji} ${c.name}` })),
          ]}
        />
      </div>
      {!q && (
        <div className="mt-2">
          <Chips value={sort} onChange={(value) => update("sort", value)} options={SORTS} />
        </div>
      )}

      <div className="mt-4 mb-2 px-1 text-[13px] font-medium text-muted">
        {books.isSuccess && (q ? T.library.results(formatNumber(total)) : T.library.books(formatNumber(total)))}
      </div>

      {books.isPending ? (
        <div className="space-y-2">
          {Array.from({ length: 6 }, (_, i) => (
            <Skeleton key={i} className="h-[92px]" />
          ))}
        </div>
      ) : books.isError ? (
        <ErrorState onRetry={() => books.refetch()} />
      ) : items.length === 0 ? (
        <Empty
          emoji={q || category ? "🔍" : "📊"}
          text={q || category || sort === "new" ? T.library.empty : T.library.emptyCollection}
        />
      ) : (
        <Card className="p-1.5">
          {items.map((book) => (
            <BookRow key={book.id} book={book} onClick={() => navigate(`/book/${book.id}`)} />
          ))}
        </Card>
      )}
      {books.hasNextPage && (
        <Button
          variant="glass"
          className="mt-3 w-full"
          loading={books.isFetchingNextPage}
          onClick={() => books.fetchNextPage()}
        >
          {T.more}
        </Button>
      )}
    </Page>
  );
}
