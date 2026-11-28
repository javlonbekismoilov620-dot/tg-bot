/** Admin API hook’lari (faqat admin bo‘limi yuklanganda ishlatiladi). */
import { keepPreviousData, useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { api, query } from "./client";
import type {
  AdminAuthor,
  AdminBook,
  AdminBookPage,
  AdminCategory,
  AdminMeta,
  AdminUserDetail,
  AdminUserPage,
  AuditPage,
  BookForm,
  BroadcastItem,
  Broadcasts,
  ClubForm,
  MarathonForm,
  PlatformStats,
  QuizForm,
  QuizPage,
  Reports,
} from "./types";

const k = {
  stats: ["admin", "stats"] as const,
  meta: ["admin", "meta"] as const,
  books: (q: string, page: number) => ["admin", "books", q, page] as const,
  book: (id: number) => ["admin", "book", id] as const,
  authors: (q: string) => ["admin", "authors", q] as const,
  categories: ["admin", "categories"] as const,
  users: (q: string, page: number) => ["admin", "users", q, page] as const,
  user: (id: number) => ["admin", "user", id] as const,
  reports: ["admin", "reports"] as const,
  broadcasts: ["admin", "broadcasts"] as const,
  audit: (page: number) => ["admin", "audit", page] as const,
  quiz: (page: number) => ["admin", "quiz", page] as const,
};

export const useAdminStats = () =>
  useQuery({ queryKey: k.stats, queryFn: () => api<PlatformStats>("/admin/stats") });

export const useAdminMeta = () =>
  useQuery({ queryKey: k.meta, queryFn: () => api<AdminMeta>("/admin/meta"), staleTime: Infinity });

export const useAdminBooks = (q: string, page: number) =>
  useQuery({
    queryKey: k.books(q, page),
    queryFn: () => api<AdminBookPage>(`/admin/books${query({ q, page })}`),
    placeholderData: keepPreviousData,
  });

export const useAdminBook = (id: number | null) =>
  useQuery({
    queryKey: k.book(id ?? 0),
    queryFn: () => api<AdminBook>(`/admin/books/${id}`),
    enabled: id !== null,
  });

export const useAdminAuthors = (q: string) =>
  useQuery({
    queryKey: k.authors(q),
    queryFn: () => api<AdminAuthor[]>(`/admin/authors${query({ q })}`),
    enabled: q.trim().length >= 2,
    placeholderData: keepPreviousData,
  });

export const useAdminCategories = () =>
  useQuery({ queryKey: k.categories, queryFn: () => api<AdminCategory[]>("/admin/categories") });

export const useAdminUsers = (q: string, page: number) =>
  useQuery({
    queryKey: k.users(q, page),
    queryFn: () => api<AdminUserPage>(`/admin/users${query({ q, page })}`),
    placeholderData: keepPreviousData,
  });

export const useAdminUser = (id: number) =>
  useQuery({ queryKey: k.user(id), queryFn: () => api<AdminUserDetail>(`/admin/users/${id}`) });

export const useReports = () => useQuery({ queryKey: k.reports, queryFn: () => api<Reports>("/admin/reports") });

export const useBroadcasts = () =>
  useQuery({
    queryKey: k.broadcasts,
    queryFn: () => api<Broadcasts>("/admin/broadcasts"),
    // Yuborilayotgan xabar bo‘lsa — progressni har 4 soniyada yangilaymiz.
    refetchInterval: (state) =>
      state.state.data?.items.some((b) => b.status === "pending" || b.status === "sending") ? 4000 : false,
  });

export const useAudit = (page: number) =>
  useQuery({
    queryKey: k.audit(page),
    queryFn: () => api<AuditPage>(`/admin/audit${query({ page })}`),
    placeholderData: keepPreviousData,
  });

export const useQuizQuestions = (page: number) =>
  useQuery({ queryKey: k.quiz(page), queryFn: () => api<QuizPage>(`/admin/quiz${query({ page })}`) });

function useInvalidate() {
  const client = useQueryClient();
  return () => client.invalidateQueries({ queryKey: ["admin"] });
}

export function useSaveBook(id: number | null) {
  const invalidate = useInvalidate();
  return useMutation({
    mutationFn: (form: BookForm) =>
      api<AdminBook>(id === null ? "/admin/books" : `/admin/books/${id}`, {
        method: id === null ? "POST" : "PUT",
        body: form,
      }),
    onSuccess: () => invalidate(),
  });
}

export function useCreateAuthor() {
  const invalidate = useInvalidate();
  return useMutation({
    mutationFn: (body: { name: string; years?: string }) =>
      api<AdminAuthor>("/admin/authors", { method: "POST", body }),
    onSuccess: () => invalidate(),
  });
}

export function useSaveCategory() {
  const invalidate = useInvalidate();
  return useMutation({
    mutationFn: ({ id, ...body }: { id?: number; name: string; emoji: string; sort_order: number; is_active: boolean }) =>
      api<AdminCategory>(id ? `/admin/categories/${id}` : "/admin/categories", {
        method: id ? "PUT" : "POST",
        body,
      }),
    onSuccess: () => invalidate(),
  });
}

export function useUserAction(id: number) {
  const invalidate = useInvalidate();
  return useMutation({
    mutationFn: (action:
      | { kind: "block"; reason: string }
      | { kind: "unblock" }
      | { kind: "role"; role: string }
      | { kind: "coins"; amount: number; note: string; key: string }) => {
      switch (action.kind) {
        case "block":
          return api<AdminUserDetail>(`/admin/users/${id}/block`, { method: "POST", body: { reason: action.reason } });
        case "unblock":
          return api<AdminUserDetail>(`/admin/users/${id}/unblock`, { method: "POST" });
        case "role":
          return api<AdminUserDetail>(`/admin/users/${id}/role`, { method: "PUT", body: { role: action.role } });
        case "coins":
          return api<AdminUserDetail>(`/admin/users/${id}/coins`, {
            method: "POST",
            body: { amount: action.amount, note: action.note },
            headers: { "Idempotency-Key": action.key },
          });
      }
    },
    onSuccess: () => invalidate(),
  });
}

export function useModerate() {
  const invalidate = useInvalidate();
  return useMutation({
    mutationFn: ({ reviewId, decision }: { reviewId: number; decision: "keep" | "hide" | "ban" }) =>
      api<void>(`/admin/reports/${reviewId}`, { method: "POST", body: { decision } }),
    onSuccess: () => invalidate(),
  });
}

export function useBroadcastActions() {
  const invalidate = useInvalidate();
  const create = useMutation({
    mutationFn: (text: string) => api<BroadcastItem>("/admin/broadcasts", { method: "POST", body: { text } }),
    onSuccess: () => invalidate(),
  });
  const cancel = useMutation({
    mutationFn: (id: number) => api<BroadcastItem>(`/admin/broadcasts/${id}/cancel`, { method: "POST" }),
    onSuccess: () => invalidate(),
  });
  return { create, cancel };
}

export function useCommunityActions() {
  const invalidate = useInvalidate();
  const club = useMutation({
    mutationFn: (body: ClubForm) => api<{ id: number }>("/admin/clubs", { method: "POST", body }),
    onSuccess: () => invalidate(),
  });
  const marathon = useMutation({
    mutationFn: (body: MarathonForm) => api<{ id: number }>("/admin/marathons", { method: "POST", body }),
    onSuccess: () => invalidate(),
  });
  const quiz = useMutation({
    mutationFn: (body: QuizForm) => api("/admin/quiz", { method: "POST", body }),
    onSuccess: () => invalidate(),
  });
  const toggleQuiz = useMutation({
    mutationFn: ({ id, active }: { id: number; active: boolean }) =>
      api(`/admin/quiz/${id}`, { method: "PATCH", body: { is_active: active } }),
    onSuccess: () => invalidate(),
  });
  return { club, marathon, quiz, toggleQuiz };
}
