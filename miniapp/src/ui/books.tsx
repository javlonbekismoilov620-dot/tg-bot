import { motion } from "framer-motion";
import { useState } from "react";

import type { BookSummary } from "../api/types";
import { authorsLine } from "../lib/format";
import { haptic } from "../lib/telegram";
import { ChevronRight } from "./Icons";
import { cx } from "./primitives";

/** Muqova bo‘lmasa — nomdan barqaror rang tanlanadi (har safar bir xil). */
const PALETTES = [
  ["#5b4bd6", "#a78bfa"],
  ["#0f766e", "#5eead4"],
  ["#9a3412", "#fdba74"],
  ["#1e3a8a", "#93c5fd"],
  ["#831843", "#f9a8d4"],
  ["#3f6212", "#bef264"],
  ["#713f12", "#fcd34d"],
  ["#334155", "#cbd5e1"],
] as const;

function paletteFor(title: string): readonly [string, string] {
  let hash = 0;
  for (const char of title) hash = (hash * 31 + char.charCodeAt(0)) >>> 0;
  return PALETTES[hash % PALETTES.length] ?? PALETTES[0];
}

function initial(title: string): string {
  const letter = title.match(/[\p{L}\p{N}]/u)?.[0] ?? "📖";
  // O‘zbekcha “O‘” va “G‘” — bitta harf.
  return /^[OoGg][‘’'`ʻ]/.test(title) ? `${title[0]!.toUpperCase()}‘` : letter.toUpperCase();
}

export function BookCover({
  book,
  className,
  large,
}: {
  book: Pick<BookSummary, "title" | "authors" | "cover_url">;
  className?: string;
  large?: boolean;
}) {
  const [failed, setFailed] = useState(false);
  const [from, to] = paletteFor(book.title);
  const showImage = book.cover_url && !failed;
  return (
    <div
      className={cx(
        "relative shrink-0 overflow-hidden rounded-[10px] shadow-[0_10px_24px_-12px_rgb(0_0_0/0.55)]",
        className,
      )}
      style={{ aspectRatio: "2 / 3", background: `linear-gradient(150deg, ${from}, ${to})` }}
    >
      {showImage ? (
        <img
          src={book.cover_url ?? undefined}
          alt=""
          loading="lazy"
          onError={() => setFailed(true)}
          className="absolute inset-0 size-full object-cover"
        />
      ) : (
        large ? (
          <div className="absolute inset-0 flex flex-col justify-between p-3 text-white">
            <span className="line-clamp-5 font-serif text-[17px] leading-[1.15] font-semibold [text-shadow:0_1px_2px_rgb(0_0_0/0.25)]">
              {book.title}
            </span>
            <span className="line-clamp-2 text-[11px] opacity-85">{authorsLine(book.authors)}</span>
          </div>
        ) : (
          // Kichik muqovada so‘zlarni bo‘lib yubormaslik uchun — nomning bosh harfi (nom yonida yozilgan).
          <div className="absolute inset-0 flex flex-col items-start justify-between p-[12%] text-white">
            <span className="font-serif text-[2.1em] leading-none font-semibold [text-shadow:0_1px_2px_rgb(0_0_0/0.25)]">
              {initial(book.title)}
            </span>
            <span className="h-px w-1/2 bg-white/60" />
          </div>
        )
      )}
      {/* Kitob umurtqasi va yorug‘lik aksi */}
      <div className="pointer-events-none absolute inset-y-0 left-0 w-[6%] bg-gradient-to-r from-black/25 to-transparent" />
      <div className="pointer-events-none absolute inset-0 bg-gradient-to-br from-white/20 via-transparent to-transparent" />
    </div>
  );
}

export function BookRow({
  book,
  meta,
  onClick,
}: {
  book: BookSummary;
  meta?: string;
  onClick: () => void;
}) {
  return (
    <motion.button
      type="button"
      whileTap={{ scale: 0.98 }}
      onClick={() => {
        haptic.tap();
        onClick();
      }}
      className="flex w-full items-center gap-3.5 rounded-2xl px-2 py-2 text-left"
    >
      <BookCover book={book} className="w-[52px]" />
      <div className="min-w-0 flex-1">
        <div className="line-clamp-2 text-[15px] leading-snug font-semibold">{book.title}</div>
        <div className="mt-0.5 truncate text-[13px] text-muted">{authorsLine(book.authors)}</div>
        {meta && <div className="mt-1 text-[12px] font-medium text-link">{meta}</div>}
      </div>
      <ChevronRight size={18} className="shrink-0 text-muted" />
    </motion.button>
  );
}

/** Gorizontal muqovalar qatori (bosh sahifa). */
export function CoverStrip({ books, onOpen }: { books: BookSummary[]; onOpen: (id: number) => void }) {
  return (
    <div className="no-scrollbar -mx-4 flex gap-3 overflow-x-auto px-4 pb-2">
      {books.map((book) => (
        <motion.button
          key={book.id}
          type="button"
          whileTap={{ scale: 0.96 }}
          onClick={() => {
            haptic.tap();
            onOpen(book.id);
          }}
          className="w-[104px] shrink-0 text-left"
        >
          <BookCover book={book} className="w-full" />
          <div className="mt-2 line-clamp-2 text-[13px] leading-snug font-semibold">{book.title}</div>
          <div className="truncate text-[12px] text-muted">{authorsLine(book.authors)}</div>
        </motion.button>
      ))}
    </div>
  );
}
