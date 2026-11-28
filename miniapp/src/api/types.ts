/** API sxemasidan (`openapi.json` → `schema.d.ts`) olingan qulay nomlar. */
import type { components } from "./schema";

type S = components["schemas"];

export type Me = S["MeOut"];
export type Level = S["LevelOut"];
export type Category = S["CategoryWithCountOut"];
export type BookSummary = S["BookSummaryOut"];
export type BookDetail = S["BookDetailOut"];
export type BookPage = S["BookPageOut"];
export type AuthorDetail = S["AuthorDetailOut"];
export type ShelfEntry = S["ShelfEntryOut"];
export type ShelfPage = S["ShelfPageOut"];
export type ShelfUpdate = S["ShelfUpdateOut"];
export type ReadingLogResult = S["ReadingLogOut"];
export type Stats = S["StatsOut"];
export type Goals = S["GoalsOut"];
export type ActiveGoal = S["ActiveGoalOut"];
export type Achievement = S["AchievementOut"];
export type Task = S["TaskOut"];
export type Coins = S["CoinsOut"];
export type Leaderboard = S["LeaderboardOut"];
export type LeaderRow = S["LeaderRowOut"];
export type ReviewPage = S["ReviewPageOut"];
export type Recommendation = S["RecommendationOut"];
export type RecommendIn = S["RecommendIn"];

export type ShelfStatus = "reading" | "want" | "finished" | "later";
export type ShelfSection = ShelfStatus | "favorites";
export type StatsRange = "week" | "month" | "year" | "all";
export type BookSort = "new" | "popular" | "trending" | "most_read" | "top_rated";
export type Metric = "pages" | "books" | "active" | "reviews";
export type Period = "week" | "month" | "year";

// ───────────────────────────── Admin ─────────────────────────────
export type PlatformStats = S["PlatformStatsOut"];
export type AdminMeta = S["AdminMetaOut"];
export type AdminBookPage = S["AdminBookPage"];
export type AdminBook = S["AdminBookOut"];
export type BookForm = S["BookForm"];
export type SourceForm = S["SourceIn"];
export type AdminAuthor = S["AdminAuthorOut"];
export type AdminCategory = S["AdminCategoryOut"];
export type AdminUserPage = S["AdminUserPage"];
export type AdminUserDetail = S["AdminUserDetail"];
export type Reports = S["ReportsOut"];
export type Broadcasts = S["BroadcastsOut"];
export type BroadcastItem = S["BroadcastOut"];
export type AuditPage = S["AuditPage"];
export type QuizPage = S["QuizPage"];
export type QuizForm = S["QuizForm"];
export type ClubForm = S["ClubForm"];
export type MarathonForm = S["MarathonForm"];
export type Role = "user" | "moderator" | "admin" | "superadmin";
