import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { MemoryRouter } from "react-router-dom";

import { ApiError } from "./api/client";
import { App } from "./App";
import "./index.css";
import { initTelegram, startParam } from "./lib/telegram";

initTelegram();

const client = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 30_000,
      refetchOnWindowFocus: false,
      // 4xx — qayta urinish foyda bermaydi (ruxsat yo‘q, topilmadi).
      retry: (count, error) => !(error instanceof ApiError && error.status < 500) && count < 2,
    },
    mutations: { retry: false },
  },
});

/** Deep link: `t.me/<bot>/app?startapp=book_12` → kitob sahifasi (orqaga — bosh sahifa). */
function initialEntries(): string[] {
  const param = startParam();
  const book = param?.match(/^book_(\d+)$/);
  if (book) return ["/", `/book/${book[1]}`];
  if (param === "recommend") return ["/", "/recommend"];
  if (param === "stats") return ["/stats"];
  return ["/"];
}

const entries = initialEntries();

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <QueryClientProvider client={client}>
      <MemoryRouter initialEntries={entries} initialIndex={entries.length - 1}>
        <App />
      </MemoryRouter>
    </QueryClientProvider>
  </StrictMode>,
);
