import { keepPreviousData, useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { notify } from "../lib/notices";
import { api, query } from "./client";
import type {
  Achievement,
  AuthorDetail,
  BookDetail,
  BookPage,
  BookSort,
  BookSummary,
  Category,
  Coins,
  Goals,
  Leaderboard,
  Me,
  Metric,
  Period,
  ReadingLogResult,
  Recommendation,
  RecommendIn,
  ReviewPage,
  ShelfPage,
  ShelfSection,
  ShelfStatus,
  ShelfUpdate,
  Stats,
  StatsRange,
  Task,
} from "./types";

export const keys = {
  me: ["me"] as const,
  categories: ["categories"] as const,
  books: (params: object) => ["books", params] as const,
  book: (id: number) => ["book", id] as const,
  author: (id: number) => ["author", id] as const,
  shelf: (section: ShelfSection) => ["shelf", section] as const,
  stats: (range: StatsRange) => ["stats", range] as const,
  goals: ["goals"] as const,
  achievements: ["achievements"] as const,
  tasks: ["tasks"] as const,
  coins: ["coins"] as const,
  leaderboard: (metric: Metric, period: Period) => ["leaderboard", metric, period] as const,
  reviews: (bookId: number) => ["reviews", bookId] as const,
  daily: ["daily-book"] as const,
};

// ───────────────────────────── O‘qish ─────────────────────────────

export const useMe = () => useQuery({ queryKey: keys.me, queryFn: () => api<Me>("/me") });

export const useCategories = () =>
  useQuery({
    queryKey: keys.categories,
    queryFn: () => api<Category[]>("/categories"),
    staleTime: 10 * 60_000,
  });

export interface BookQuery {
  q?: string;
  category?: number;
  sort?: BookSort;
  page?: number;
}

export const useBooks = (params: BookQuery) =>
  useQuery({
    queryKey: keys.books(params),
    queryFn: ({ signal }) =>
      api<BookPage>(`/books${query({ ...params, page_size: 20 })}`, { signal }),
    placeholderData: keepPreviousData,
  });

export const useBook = (id: number) =>
  useQuery({ queryKey: keys.book(id), queryFn: () => api<BookDetail>(`/books/${id}`) });

export const useAuthor = (id: number) =>
  useQuery({ queryKey: keys.author(id), queryFn: () => api<AuthorDetail>(`/authors/${id}`) });

export const useShelf = (section: ShelfSection) =>
  useQuery({
    queryKey: keys.shelf(section),
    queryFn: () => api<ShelfPage>(`/shelf${query({ section, page_size: 50 })}`),
  });

export const useStats = (range: StatsRange) =>
  useQuery({
    queryKey: keys.stats(range),
    queryFn: () => api<Stats>(`/stats${query({ range })}`),
    placeholderData: keepPreviousData,
  });

export const useGoals = () => useQuery({ queryKey: keys.goals, queryFn: () => api<Goals>("/goals") });

export const useAchievements = () =>
  useQuery({ queryKey: keys.achievements, queryFn: () => api<Achievement[]>("/achievements") });

export const useTasks = () =>
  useQuery({ queryKey: keys.tasks, queryFn: () => api<Task[]>("/tasks/today") });

export const useCoins = () => useQuery({ queryKey: keys.coins, queryFn: () => api<Coins>("/coins") });

export const useLeaderboard = (metric: Metric, period: Period) =>
  useQuery({
    queryKey: keys.leaderboard(metric, period),
    queryFn: () => api<Leaderboard>(`/leaderboards/${metric}${query({ period })}`),
    placeholderData: keepPreviousData,
  });

export const useReviews = (bookId: number) =>
  useQuery({
    queryKey: keys.reviews(bookId),
    queryFn: () => api<ReviewPage>(`/books/${bookId}/reviews`),
  });

export const useDailyBook = () =>
  useQuery({
    queryKey: keys.daily,
    queryFn: () => api<BookSummary | null>("/recommendations/daily"),
    staleTime: 30 * 60_000,
  });

// ───────────────────────────── Yozish ─────────────────────────────

/** Mukofot, statistika va javonga ta’sir qiladigan amaldan keyin tegishli ma’lumotlarni yangilash. */
function useRefreshProgress() {
  const client = useQueryClient();
  return () =>
    Promise.all(
      [["me"], ["shelf"], ["stats"], ["goals"], ["tasks"], ["achievements"], ["coins"], ["book"]].map(
        (queryKey) => client.invalidateQueries({ queryKey }),
      ),
    );
}

export interface ShelfChange {
  status?: ShelfStatus;
  is_favorite?: boolean;
  rating?: number;
}

export function useUpdateShelf(bookId: number) {
  const refresh = useRefreshProgress();
  return useMutation({
    mutationFn: (change: ShelfChange) =>
      api<ShelfUpdate>(`/shelf/${bookId}`, { method: "PUT", body: change }),
    onSuccess: async (result) => {
      notify(result.notices);
      await refresh();
    },
  });
}

export function useRemoveFromShelf(bookId: number) {
  const refresh = useRefreshProgress();
  return useMutation({
    mutationFn: () => api<void>(`/shelf/${bookId}`, { method: "DELETE" }),
    onSuccess: () => refresh(),
  });
}

export function useLogReading() {
  const refresh = useRefreshProgress();
  return useMutation({
    mutationFn: (body: { book_id?: number; pages: number; minutes: number }) =>
      api<ReadingLogResult>("/reading-logs", { method: "POST", body }),
    onSuccess: async (result) => {
      notify(result.notices);
      await refresh();
    },
  });
}

export function useCreateGoal() {
  const refresh = useRefreshProgress();
  return useMutation({
    mutationFn: (body: { period: string; unit: string; target: number }) =>
      api<Goals>("/goals", { method: "POST", body }),
    onSuccess: () => refresh(),
  });
}

export function useArchiveGoal() {
  const refresh = useRefreshProgress();
  return useMutation({
    mutationFn: (id: number) => api<void>(`/goals/${id}`, { method: "DELETE" }),
    onSuccess: () => refresh(),
  });
}

export function useUpdateSettings() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: (body: {
      display_name?: string;
      reminder_time?: string;
      is_profile_public?: boolean;
      show_in_leaderboard?: boolean;
    }) => api<void>("/me/settings", { method: "PATCH", body }),
    onSuccess: () => client.invalidateQueries({ queryKey: keys.me }),
  });
}

export function useRecommend() {
  return useMutation({
    mutationFn: (body: RecommendIn) =>
      api<Recommendation>("/recommendations", { method: "POST", body }),
  });
}
