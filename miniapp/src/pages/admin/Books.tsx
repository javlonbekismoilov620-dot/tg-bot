import { useEffect, useState } from "react";
import { useNavigate, useParams, useSearchParams } from "react-router-dom";

import {
  useAdminAuthors,
  useAdminBook,
  useAdminBooks,
  useAdminCategories,
  useAdminMeta,
  useCreateAuthor,
  useSaveBook,
} from "../../api/admin";
import type { AdminBook, BookForm, SourceForm } from "../../api/types";
import { push } from "../../lib/notices";
import { BookCover } from "../../ui/books";
import { Empty, ErrorState } from "../../ui/feedback";
import { PlusIcon, SearchIcon, TrashIcon } from "../../ui/Icons";
import { Page } from "../../ui/layout";
import { Button, Card, SectionTitle, Skeleton, cx } from "../../ui/primitives";
import { Badge, Field, Input, Pager, Select, Switch, TextArea, nullable, numberOrNull } from "./form";
import { A, errorText } from "./texts";

export function AdminBooksPage() {
  const navigate = useNavigate();
  const [params, setParams] = useSearchParams();
  const [text, setText] = useState(params.get("q") ?? "");
  const page = Number(params.get("page") ?? 0);
  const q = params.get("q") ?? "";
  const books = useAdminBooks(q, page);

  useEffect(() => {
    const timer = window.setTimeout(() => {
      if (text.trim() !== q) setParams(text.trim() ? { q: text.trim() } : {}, { replace: true });
    }, 350);
    return () => window.clearTimeout(timer);
  }, [text, q, setParams]);

  return (
    <Page
      title={A.sections.books}
      subtitle={books.data ? `${books.data.total}` : undefined}
      action={
        <Button size="sm" onClick={() => navigate("new")}>
          <PlusIcon size={18} /> {A.books.new}
        </Button>
      }
    >
      <label className="glass flex h-11 items-center gap-2.5 rounded-2xl px-4">
        <SearchIcon size={18} className="text-muted" />
        <input
          type="search"
          value={text}
          onChange={(event) => setText(event.target.value)}
          placeholder={A.search}
          className="h-full w-full bg-transparent text-[15px] outline-none placeholder:text-muted"
        />
      </label>
      <div className="mt-3">
        {books.isPending ? (
          <Skeleton className="h-80" />
        ) : books.isError ? (
          <ErrorState onRetry={() => books.refetch()} />
        ) : books.data.items.length === 0 ? (
          <Empty emoji="📚" text={A.empty} />
        ) : (
          <Card className="divide-y divide-[var(--hairline)] px-3">
            {books.data.items.map((book) => (
              <button
                key={book.id}
                type="button"
                onClick={() => navigate(String(book.id))}
                className="flex w-full items-center gap-3 py-2.5 text-left"
              >
                <BookCover book={book} className="w-10" />
                <div className="min-w-0 flex-1">
                  <div className="truncate text-[15px] font-semibold">{book.title}</div>
                  <div className="truncate text-[12.5px] text-muted">{book.authors.map((a) => a.name).join(", ")}</div>
                </div>
                <Badge tone={book.is_published ? "success" : "muted"}>{book.is_published ? A.published : A.draft}</Badge>
              </button>
            ))}
          </Card>
        )}
        {books.data && (
          <Pager
            page={books.data.page}
            pages={books.data.pages}
            onPage={(next) => setParams({ ...(q ? { q } : {}), page: String(next) }, { replace: true })}
          />
        )}
      </div>
    </Page>
  );
}

interface Draft {
  title: string;
  original_title: string;
  description: string;
  language: string;
  publication_year: string;
  page_count: string;
  isbn: string;
  cover_url: string;
  is_published: boolean;
  authors: { id: number; name: string }[];
  category_ids: number[];
  tags: string;
  sources: SourceForm[];
}

const EMPTY: Draft = {
  title: "", original_title: "", description: "", language: "uz", publication_year: "", page_count: "",
  isbn: "", cover_url: "", is_published: true, authors: [], category_ids: [], tags: "", sources: [],
}; // prettier-ignore

function fromBook(book: AdminBook): Draft {
  return {
    title: book.title,
    original_title: book.original_title ?? "",
    description: book.description ?? "",
    language: book.language ?? "",
    publication_year: book.publication_year?.toString() ?? "",
    page_count: book.page_count?.toString() ?? "",
    isbn: book.isbn ?? "",
    cover_url: book.cover_url ?? "",
    is_published: book.is_published,
    authors: book.authors,
    category_ids: book.category_ids,
    tags: book.tags.join(", "),
    sources: book.sources.map((s) => ({ kind: s.kind as SourceForm["kind"], label: s.label, url: s.url, license_note: s.license_note })),
  };
}

function toForm(draft: Draft): BookForm {
  return {
    title: draft.title.trim(),
    original_title: nullable(draft.original_title),
    description: nullable(draft.description),
    language: nullable(draft.language),
    publication_year: numberOrNull(draft.publication_year),
    page_count: numberOrNull(draft.page_count),
    isbn: nullable(draft.isbn),
    cover_url: nullable(draft.cover_url),
    is_published: draft.is_published,
    author_ids: draft.authors.map((a) => a.id),
    category_ids: draft.category_ids,
    tags: draft.tags.split(",").map((t) => t.trim()).filter((t) => t.length >= 2),
    sources: draft.sources.map((s) => ({ ...s, license_note: s.license_note?.trim() || null })),
  };
}

function AuthorPicker({ value, onChange }: { value: Draft["authors"]; onChange: (v: Draft["authors"]) => void }) {
  const [q, setQ] = useState("");
  const authors = useAdminAuthors(q);
  const create = useCreateAuthor();
  const chosen = new Set(value.map((a) => a.id));
  return (
    <div>
      <div className="mb-2 flex flex-wrap gap-2">
        {value.map((author) => (
          <button
            key={author.id}
            type="button"
            onClick={() => onChange(value.filter((a) => a.id !== author.id))}
            className="rounded-full bg-accent px-3 py-1.5 text-[13px] font-semibold text-on-accent"
          >
            {author.name} ✕
          </button>
        ))}
      </div>
      <Input value={q} onChange={(e) => setQ(e.target.value)} placeholder={A.books.authorSearch} />
      {q.trim().length >= 2 && (
        <div className="mt-2 flex flex-wrap gap-2">
          {(authors.data ?? [])
            .filter((a) => !chosen.has(a.id))
            .map((author) => (
              <button
                key={author.id}
                type="button"
                onClick={() => {
                  onChange([...value, { id: author.id, name: author.name }]);
                  setQ("");
                }}
                className="glass rounded-full px-3 py-1.5 text-[13px]"
              >
                + {author.name}
                {author.years ? ` (${author.years})` : ""}
              </button>
            ))}
          <button
            type="button"
            disabled={create.isPending}
            onClick={() =>
              create.mutate(
                { name: q.trim() },
                {
                  onSuccess: (author) => {
                    onChange([...value, { id: author.id, name: author.name }]);
                    setQ("");
                  },
                  onError: (error) => push(errorText(error), "error"),
                },
              )
            }
            className="rounded-full border border-dashed border-[var(--glass-border)] px-3 py-1.5 text-[13px] text-link"
          >
            {A.books.newAuthor}: «{q.trim()}»
          </button>
        </div>
      )}
    </div>
  );
}

export function AdminBookEditPage() {
  const { id } = useParams();
  const navigate = useNavigate();
  const bookId = id === "new" ? null : Number(id);
  const book = useAdminBook(bookId);
  const meta = useAdminMeta();
  const categories = useAdminCategories();
  const save = useSaveBook(bookId);
  const [draft, setDraft] = useState<Draft | null>(bookId === null ? EMPTY : null);

  useEffect(() => {
    if (book.data && draft === null) setDraft(fromBook(book.data));
  }, [book.data, draft]);

  if (bookId !== null && book.isError) return <ErrorState onRetry={() => book.refetch()} />;
  if (draft === null) return <Page><Skeleton className="h-96" /></Page>;

  const set = <K extends keyof Draft>(key: K, value: Draft[K]) => setDraft({ ...draft, [key]: value });
  const setSource = (index: number, patch: Partial<SourceForm>) =>
    set("sources", draft.sources.map((s, i) => (i === index ? { ...s, ...patch } : s)));
  const fileKinds = new Set(meta.data?.file_kinds ?? []);

  const submit = () =>
    save.mutate(toForm(draft), {
      onSuccess: (saved) => {
        push(A.saved);
        if (bookId === null) navigate(`../${saved.id}`, { replace: true, relative: "path" });
        else setDraft(fromBook(saved));
      },
      onError: (error) => push(errorText(error), "error"),
    });

  return (
    <Page title={bookId === null ? A.books.new : A.books.edit}>
      <Card className="space-y-4 p-4">
        <Field label={A.books.title}>
          <Input value={draft.title} onChange={(e) => set("title", e.target.value)} maxLength={255} />
        </Field>
        <Field label={A.books.originalTitle}>
          <Input value={draft.original_title} onChange={(e) => set("original_title", e.target.value)} maxLength={255} />
        </Field>
        <Field label={A.books.authors}>
          <AuthorPicker value={draft.authors} onChange={(v) => set("authors", v)} />
        </Field>
        <Field label={A.books.categories}>
          <div className="flex flex-wrap gap-2">
            {(categories.data ?? []).map((category) => {
              const active = draft.category_ids.includes(category.id);
              return (
                <button
                  key={category.id}
                  type="button"
                  onClick={() =>
                    set(
                      "category_ids",
                      active ? draft.category_ids.filter((c) => c !== category.id) : [...draft.category_ids, category.id].slice(0, 5),
                    )
                  }
                  className={cx(
                    "rounded-full px-3 py-1.5 text-[13px] font-medium",
                    active ? "bg-accent text-on-accent" : "glass",
                    !category.is_active && "opacity-50",
                  )}
                >
                  {category.emoji} {category.name}
                </button>
              );
            })}
          </div>
        </Field>
        <Field label={A.books.description}>
          <TextArea value={draft.description} onChange={(e) => set("description", e.target.value)} maxLength={5000} />
        </Field>
        <div className="grid grid-cols-2 gap-3">
          <Field label={A.books.language}>
            <Select
              value={draft.language}
              onChange={(v) => set("language", v)}
              options={[{ value: "", label: A.books.noLanguage }, ...(meta.data?.languages ?? []).map((l) => ({ value: l.code, label: l.name }))]}
            />
          </Field>
          <Field label={A.books.pages}>
            <Input inputMode="numeric" value={draft.page_count} onChange={(e) => set("page_count", e.target.value.replace(/\D/g, ""))} />
          </Field>
          <Field label={A.books.year}>
            <Input inputMode="numeric" value={draft.publication_year} onChange={(e) => set("publication_year", e.target.value.replace(/[^\d-]/g, ""))} />
          </Field>
          <Field label={A.books.isbn}>
            <Input value={draft.isbn} onChange={(e) => set("isbn", e.target.value)} maxLength={17} />
          </Field>
        </div>
        <Field label={A.books.cover}>
          <div className="flex items-center gap-3">
            <BookCover book={{ title: draft.title || "?", authors: draft.authors, cover_url: draft.cover_url || null }} className="w-12" />
            <Input value={draft.cover_url} onChange={(e) => set("cover_url", e.target.value)} inputMode="url" placeholder="https://" />
          </div>
        </Field>
        <Field label={A.books.tags}>
          <Input value={draft.tags} onChange={(e) => set("tags", e.target.value)} />
        </Field>
        <Switch label={A.books.isPublished} checked={draft.is_published} onChange={(v) => set("is_published", v)} />
      </Card>

      <SectionTitle>{A.books.sources}</SectionTitle>
      <p className="mb-2 px-1 text-[12.5px] leading-relaxed text-muted">{A.books.copyright}</p>
      <div className="space-y-3">
        {draft.sources.map((source, index) => (
          <Card key={index} className="space-y-3 p-4">
            <div className="flex gap-2">
              <div className="flex-1">
                <Select
                  value={source.kind}
                  onChange={(v) => setSource(index, { kind: v as SourceForm["kind"] })}
                  options={(meta.data?.source_kinds ?? []).map((k) => ({ value: k.code, label: k.name }))}
                />
              </div>
              <button
                type="button"
                aria-label={A.remove}
                onClick={() => set("sources", draft.sources.filter((_, i) => i !== index))}
                className="rounded-xl px-3 text-danger"
              >
                <TrashIcon size={20} />
              </button>
            </div>
            <Input value={source.label} onChange={(e) => setSource(index, { label: e.target.value })} placeholder={A.books.sourceLabel} maxLength={64} />
            <Input value={source.url} onChange={(e) => setSource(index, { url: e.target.value })} placeholder={A.books.sourceUrl} inputMode="url" />
            {fileKinds.has(source.kind) && (
              <Input
                value={source.license_note ?? ""}
                onChange={(e) => setSource(index, { license_note: e.target.value })}
                placeholder={A.books.license}
                maxLength={255}
              />
            )}
          </Card>
        ))}
        {draft.sources.length < 10 && (
          <Button
            variant="glass"
            className="w-full"
            onClick={() => set("sources", [...draft.sources, { kind: "read_online", label: "", url: "https://", license_note: null }])}
          >
            <PlusIcon size={18} /> {A.books.addSource}
          </Button>
        )}
      </div>

      <Button className="mt-5 w-full" onClick={submit} loading={save.isPending} disabled={!draft.title.trim()}>
        {bookId === null ? A.create : A.save}
      </Button>
    </Page>
  );
}
