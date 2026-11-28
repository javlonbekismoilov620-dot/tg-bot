/** Raqam va sanalarni o‘zbekcha ko‘rsatish (bot bilan bir xil uslub). */

const NBSP = " ";

export function formatNumber(value: number): string {
  return Math.round(value)
    .toString()
    .replace(/\B(?=(\d{3})+(?!\d))/g, NBSP);
}

export const MONTHS = [
  "yanvar", "fevral", "mart", "aprel", "may", "iyun",
  "iyul", "avgust", "sentabr", "oktabr", "noyabr", "dekabr",
] as const; // prettier-ignore

export const MONTHS_SHORT = [
  "Yan", "Fev", "Mar", "Apr", "May", "Iyn", "Iyl", "Avg", "Sen", "Okt", "Noy", "Dek",
] as const; // prettier-ignore

export const WEEKDAYS_SHORT = ["Du", "Se", "Ch", "Pa", "Ju", "Sh", "Ya"] as const;

/** `2026-11-28` → `28-noyabr`; `withYear` — `28-noyabr, 2026`. */
export function formatDate(iso: string, withYear = false): string {
  const [year, month, day] = iso.slice(0, 10).split("-").map(Number);
  if (!year || !month || !day) return iso;
  const text = `${day}-${MONTHS[month - 1]}`;
  return withYear ? `${text}, ${year}` : text;
}

export function parseDate(iso: string): Date {
  const [year, month, day] = iso.slice(0, 10).split("-").map(Number);
  return new Date(year ?? 1970, (month ?? 1) - 1, day ?? 1);
}

/** Miloddan avvalgi yillar manfiy saqlanadi (bot bilan bir xil). */
export function formatYear(year: number): string {
  return year < 0 ? `mil. avv. ${-year}-yil` : `${year}-yil`;
}

export function authorsLine(authors: readonly { name: string }[]): string {
  return authors.map((author) => author.name).join(", ");
}

export function plural(n: number, word: string): string {
  // O‘zbek tilida son bilan ot birlikda qoladi: “5 kitob”, “1 kitob”.
  return `${formatNumber(n)} ${word}`;
}
