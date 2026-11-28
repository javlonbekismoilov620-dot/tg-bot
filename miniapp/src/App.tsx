import { AnimatePresence } from "framer-motion";
import { Suspense, lazy, useEffect } from "react";
import { Route, Routes, useLocation, useNavigate } from "react-router-dom";

import { ApiError } from "./api/client";
import { useMe } from "./api/hooks";
import { bindBackButton, closeApp, isInsideTelegram } from "./lib/telegram";
import { AchievementsPage } from "./pages/Achievements";
import { AuthorPage } from "./pages/Author";
import { BookPage } from "./pages/Book";
import { CoinsPage } from "./pages/Coins";
import { GoalsPage } from "./pages/Goals";
import { HomePage } from "./pages/Home";
import { LeaderboardPage } from "./pages/Leaderboard";
import { LibraryPage } from "./pages/Library";
import { ProfilePage } from "./pages/Profile";
import { RecommendPage } from "./pages/Recommend";
import { ShelfPage } from "./pages/Shelf";
import { StatsPage } from "./pages/Stats";

// Admin panel alohida bo‘lakda: oddiy kitobxonlar bu kodni umuman yuklab olmaydi.
const AdminApp = lazy(() => import("./pages/admin"));
import { T } from "./texts";
import { Centered, ErrorState, Toasts } from "./ui/feedback";
import { TAB_ROOTS, TabBar } from "./ui/layout";
import { Button, Skeleton } from "./ui/primitives";

function useTelegramBackButton() {
  const location = useLocation();
  const navigate = useNavigate();
  const isRoot = (TAB_ROOTS as readonly string[]).includes(location.pathname);
  useEffect(
    () => bindBackButton(!isRoot, () => (location.key === "default" ? navigate("/") : navigate(-1))),
    [isRoot, location.key, navigate],
  );
  return isRoot;
}

function Splash() {
  return (
    <div className="relative z-10 mx-auto max-w-xl space-y-3 px-4" style={{ paddingTop: "calc(var(--safe-top) + 20px)" }}>
      <Skeleton className="h-9 w-48" />
      <Skeleton className="h-36" />
      <Skeleton className="h-24" />
      <Skeleton className="h-44" />
    </div>
  );
}

function Gate({ children }: { children: React.ReactNode }) {
  const me = useMe();
  if (!isInsideTelegram) return <Centered emoji="📱" title={T.outside.title} text={T.outside.text} />;
  if (me.isPending) return <Splash />;
  if (me.isError) {
    const status = me.error instanceof ApiError ? me.error.status : 0;
    if (status === 401) return <Centered emoji="⏳" title={T.expired.title} text={T.expired.text} />;
    if (status === 403) return <Centered emoji="🔒" title={T.blocked.title} text={T.blocked.text} />;
    return <ErrorState onRetry={() => me.refetch()} />;
  }
  if (!me.data.is_onboarded) {
    return (
      <Centered
        emoji="👋"
        title={T.notOnboarded.title}
        text={T.notOnboarded.text}
        action={<Button onClick={closeApp}>{T.notOnboarded.button}</Button>}
      />
    );
  }
  return <>{children}</>;
}

export function App() {
  const location = useLocation();
  const isRoot = useTelegramBackButton();

  return (
    <>
      <div className="ambient" aria-hidden="true" />
      <Toasts />
      <Gate>
        <AnimatePresence mode="wait" initial={false}>
          <Routes location={location} key={location.pathname}>
            <Route path="/" element={<HomePage />} />
            <Route path="/library" element={<LibraryPage />} />
            <Route path="/shelf" element={<ShelfPage />} />
            <Route path="/stats" element={<StatsPage />} />
            <Route path="/profile" element={<ProfilePage />} />
            <Route path="/book/:id" element={<BookPage />} />
            <Route path="/author/:id" element={<AuthorPage />} />
            <Route path="/goals" element={<GoalsPage />} />
            <Route path="/achievements" element={<AchievementsPage />} />
            <Route path="/leaderboard" element={<LeaderboardPage />} />
            <Route path="/coins" element={<CoinsPage />} />
            <Route path="/recommend" element={<RecommendPage />} />
            <Route
              path="/admin/*"
              element={
                <Suspense fallback={<Splash />}>
                  <AdminApp />
                </Suspense>
              }
            />
            <Route path="*" element={<HomePage />} />
          </Routes>
        </AnimatePresence>
        {isRoot && <TabBar />}
      </Gate>
    </>
  );
}
