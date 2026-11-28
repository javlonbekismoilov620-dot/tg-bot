# Ma’lumotlar bazasi

PostgreSQL 16. Barcha vaqtlar `timestamptz` (UTC), biznes-hisoblar Toshkent vaqti bilan.
Enum qiymatlari `VARCHAR` sifatida saqlanadi va Python’da tekshiriladi — yangi qiymat
qo‘shish migratsiya talab qilmaydi. Constraint nomlari bir xil qoida bo‘yicha (`db/base.py`).

## Joriy sxema (Sprint 1)

```mermaid
erDiagram
    users ||--o{ user_favorite_categories : tanlaydi
    categories ||--o{ user_favorite_categories : ""
    users ||--o{ reading_goals : qo‘yadi
    users ||--o{ coin_transactions : "egasi"
    users ||--o{ coin_transactions : "admin (actor)"
    users ||--o{ audit_logs : "actor"

    users {
        bigint id PK
        bigint telegram_id UK
        varchar username
        varchar first_name
        varchar display_name
        varchar_arr interests
        varchar role "user|moderator|admin|superadmin"
        bool is_blocked
        int coin_balance "CHECK >= 0"
        int xp "CHECK >= 0"
        bool is_profile_public
        bool show_in_leaderboard
        timestamptz onboarded_at
        timestamptz last_seen_at
    }
    categories {
        int id PK
        varchar slug UK
        varchar name
        varchar emoji
        int sort_order
        bool is_active
    }
    user_favorite_categories {
        bigint user_id PK,FK
        int category_id PK,FK
    }
    reading_goals {
        bigint id PK
        bigint user_id FK
        varchar period "week|month|year"
        varchar unit "books|pages"
        int target "CHECK > 0"
        varchar preset_code
        bool is_active
        timestamptz archived_at
    }
    coin_transactions {
        bigint id PK
        bigint user_id FK
        int amount "CHECK <> 0"
        int balance_after "CHECK >= 0"
        varchar reason
        varchar idempotency_key UK
        jsonb meta
        bigint actor_id FK
    }
    audit_logs {
        bigint id PK
        bigint actor_id FK
        varchar action
        varchar target_type
        varchar target_id
        jsonb meta
    }
    account_tombstones {
        bigint id PK
        varchar telegram_id_hash UK "HMAC-SHA256"
        timestamptz deleted_at
    }
```

### Muhim cheklovlar

| Cheklov | Maqsadi |
|---|---|
| `uq_users_telegram_id` | Bir Telegram hisobi — bitta foydalanuvchi (poygaga chidamli `INSERT … ON CONFLICT`) |
| `ck_users_coin_balance_non_negative` | Balans hech qachon manfiy bo‘lmaydi |
| `uq_coin_transactions_idempotency_key` | Bir mukofot ikki marta berilmaydi |
| `uq_reading_goals_active_user_period_unit` (partial, `WHERE is_active`) | Bir davr va birlikda bitta faol maqsad |
| `ON DELETE CASCADE` (users → bog‘liq jadvallar) | Hisob o‘chirilganda shaxsiy ma’lumot qolmaydi |
| `ON DELETE SET NULL` (`actor_id`) | Audit izi admin o‘chirilsa ham saqlanadi |

## Rejalashtirilgan jadvallar

| Sprint | Jadvallar |
|---|---|
| 2 — Kutubxona | `authors`, `publishers`, `books` (FTS `tsvector`, lotin+kirill normallashtirilgan maydon), `book_authors`, `book_categories`, `tags`, `book_tags`, `book_sources` (litsenziya turi + CHECK) |
| 3 — Javon va statistika | `shelf_entries` (holat: o‘qimoqchiman / o‘qiyapman / tugatdim / keyinroq; sevimli; joriy sahifa), `reading_logs` (sana, sahifa, daqiqa), `notes` |
| 4 — Gamifikatsiya | `achievements`, `user_achievements`, `goal_periods` (bajarilgan davrlar), `xp_events`, `daily_tasks`, `user_task_completions`, `shop_items`, `purchases` |
| 5 — Hamjamiyat | `reviews`, `review_votes`, `quizzes`, `quiz_questions`, `quiz_options`, `quiz_attempts`, `clubs`, `club_members`, `marathons`, `marathon_participants`, `reports`, `moderation_actions`, `referrals` |
| 6 — AI | `recommendation_requests`, `recommendation_items` (sabab bilan), `ai_provider_usage` |
| 8 — Admin | `broadcasts`, `broadcast_deliveries`, `admin_sessions` (audit), `feature_flags` |

Har bir yangi jadval alohida Alembic migratsiyasi bilan qo‘shiladi; testlar migratsiyadan keyin
model va sxema o‘rtasida farq yo‘qligini tekshiradi (`test_migrations_match_models`).
