/** Admin panel (alohida bo‘lak — oddiy foydalanuvchilar bu kodni yuklab olmaydi). Himoya — serverda. */
import { Route, Routes, useNavigate } from "react-router-dom";

import { useMe } from "../../api/hooks";
import type { Role } from "../../api/types";
import { formatNumber } from "../../lib/format";
import { Centered, ErrorState } from "../../ui/feedback";
import { ChevronRight } from "../../ui/Icons";
import { Page } from "../../ui/layout";
import { Card, Skeleton } from "../../ui/primitives";
import { useAdminStats } from "../../api/admin";
import { AuditPage } from "./Audit";
import { AdminBookEditPage, AdminBooksPage } from "./Books";
import { BroadcastPage } from "./Broadcast";
import { CategoriesPage } from "./Categories";
import { CommunityPage } from "./Community";
import { ReportsPage } from "./Reports";
import { A } from "./texts";
import { AdminUserPage, AdminUsersPage } from "./Users";

const RANK: Record<Role, number> = { user: 0, moderator: 1, admin: 2, superadmin: 3 };

export function isStaff(role: string | undefined): boolean {
  return (RANK[role as Role] ?? 0) >= RANK.moderator;
}

const SECTIONS = [
  { to: "books", label: A.sections.books, emoji: "📚", min: "admin" },
  { to: "users", label: A.sections.users, emoji: "👥", min: "admin" },
  { to: "reports", label: A.sections.reports, emoji: "🛡", min: "moderator" },
  { to: "broadcast", label: A.sections.broadcast, emoji: "📣", min: "admin" },
  { to: "community", label: A.sections.community, emoji: "🧩", min: "admin" },
  { to: "categories", label: A.sections.categories, emoji: "🏷", min: "admin" },
  { to: "audit", label: A.sections.audit, emoji: "📜", min: "admin" },
] as const;

function Dashboard({ role }: { role: Role }) {
  const navigate = useNavigate();
  const isAdmin = RANK[role] >= RANK.admin;
  const stats = useAdminStats();
  const s = stats.data;
  const cells = s
    ? [
        [A.stats.users, s.total_users],
        [A.stats.onboarded, s.onboarded_users],
        [A.stats.today, s.new_today],
        [A.stats.active, s.active_7d],
        [A.stats.books, s.books],
        [A.stats.authors, s.authors],
        [A.stats.coins, s.coins_issued],
        [A.stats.reports, s.open_reports],
        [A.stats.searches, s.searches_7d],
        [A.stats.zero, s.zero_result_7d],
      ]
    : [];
  return (
    <Page title={A.title} subtitle={A.roles[role]}>
      {isAdmin &&
        (stats.isPending ? (
          <Skeleton className="h-44" />
        ) : stats.isError ? (
          <ErrorState onRetry={() => stats.refetch()} />
        ) : (
          <Card className="grid grid-cols-2 gap-x-4 gap-y-3 p-4">
            {cells.map(([label, value]) => (
              <div key={label as string}>
                <div className="text-[20px] font-bold tabular-nums">{formatNumber(value as number)}</div>
                <div className="text-[12px] text-muted">{label}</div>
              </div>
            ))}
          </Card>
        ))}
      <Card className="mt-3 divide-y divide-[var(--hairline)] px-4">
        {SECTIONS.filter((section) => RANK[role] >= RANK[section.min]).map((section) => (
          <button
            key={section.to}
            type="button"
            onClick={() => navigate(section.to)}
            className="flex w-full items-center gap-3 py-3.5 text-left"
          >
            <span className="text-[20px]" aria-hidden="true">
              {section.emoji}
            </span>
            <span className="flex-1 text-[15px] font-semibold">{section.label}</span>
            <ChevronRight size={18} className="text-muted" />
          </button>
        ))}
      </Card>
    </Page>
  );
}

export default function AdminApp() {
  const me = useMe().data;
  const role = (me?.role ?? "user") as Role;
  if (!isStaff(role)) return <Centered emoji="🔒" title="Ruxsat yo‘q" text="Bu bo‘lim faqat moderator va adminlar uchun." />;
  const isAdmin = RANK[role] >= RANK.admin;
  return (
    <Routes>
      <Route index element={<Dashboard role={role} />} />
      <Route path="reports" element={<ReportsPage />} />
      {isAdmin && (
        <>
          <Route path="books" element={<AdminBooksPage />} />
          <Route path="books/:id" element={<AdminBookEditPage />} />
          <Route path="users" element={<AdminUsersPage />} />
          <Route path="users/:id" element={<AdminUserPage canGrantRoles={role === "superadmin"} />} />
          <Route path="broadcast" element={<BroadcastPage />} />
          <Route path="community" element={<CommunityPage />} />
          <Route path="categories" element={<CategoriesPage />} />
          <Route path="audit" element={<AuditPage />} />
        </>
      )}
      <Route path="*" element={<Dashboard role={role} />} />
    </Routes>
  );
}
