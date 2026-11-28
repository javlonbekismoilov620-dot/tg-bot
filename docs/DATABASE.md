# Ma’lumotlar bazasi

PostgreSQL 16. Barcha vaqtlar `timestamptz` (UTC), biznes-hisoblar Toshkent vaqti bilan.
Enum qiymatlari `VARCHAR` sifatida saqlanadi va Python’da tekshiriladi — yangi qiymat
qo‘shish migratsiya talab qilmaydi. Constraint nomlari bir xil qoida bo‘yicha (`db/base.py`).

## Joriy sxema

### Foydalanuvchilar va gamifikatsiya (Sprint 1)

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


### Kutubxona katalogi (Sprint 2)

```mermaid
erDiagram
    books ||--o{ book_authors : ""
    authors ||--o{ book_authors : ""
    books ||--o{ book_categories : ""
    categories ||--o{ book_categories : ""
    books ||--o{ book_tags : ""
    tags ||--o{ book_tags : ""
    publishers ||--o{ books : nashr
    books ||--o{ book_sources : "qonuniy manbalar"
    books ||--o{ book_views : ""
    users ||--o{ book_views : ""
    users ||--o{ search_queries : ""

    books {
        int id PK
        varchar slug UK
        varchar title
        varchar original_title
        text description
        varchar language "asl tili, ISO 639-1"
        smallint publication_year "-3000..2100"
        int page_count "CHECK > 0"
        varchar isbn UK "ISBN-10/13 format CHECK"
        int publisher_id FK
        varchar cover_url "https only"
        bool is_published
        text search_text "normallashtirilgan, GIN trgm"
    }
    authors {
        int id PK
        varchar slug UK
        varchar name
        varchar years
        text bio
        text search_text "GIN trgm"
    }
    book_sources {
        int id PK
        int book_id FK
        varchar kind "public_domain_file|licensed_file|read_online|buy"
        varchar label
        varchar url "https only"
        varchar license_note "fayl uchun majburiy"
        bool is_active
    }
    book_views {
        bigint user_id PK,FK
        int book_id PK,FK
        date viewed_on PK
    }
    search_queries {
        bigint id PK
        bigint user_id FK
        varchar query
        varchar normalized
        int results_count
    }
```

**Qidiruv.** `books.search_text` = nom + asl nom + mualliflar + teglar + janrlar,
`core.text_search.normalize` orqali (kichik harf, kirill → lotin, apostroflarsiz). So‘rov ham
xuddi shunday normallashtiriladi; mos kelish — barcha so‘zlar (`LIKE`, trigram indeks) yoki
`word_similarity ≥ 0.55` (xatolarga chidamlilik). Tartib: nom boshidan mos → barcha so‘zlar
mos → o‘xshashlik → alifbo.

**Mashhurlik.** `book_views` — foydalanuvchi + kitob + kun bo‘yicha bitta yozuv. “Eng
mashhurlari” — noyob kitobxonlar (barcha vaqt), “Trenddagi” — so‘nggi 7 kun.

### Javon va o‘qish jurnali (Sprint 3)

| Jadval | Asosiy maydonlar | Cheklovlar |
|---|---|---|
| `shelf_entries` | `user_id`, `book_id`, `status` (want/reading/finished/later), `is_favorite`, `current_page`, `rating`, `note`, `started_at`, `finished_at` | UNIQUE(user, book), baho 1–5, holat ro‘yxatdan |
| `reading_logs` | `user_id`, `book_id?`, `logged_on`, `pages`, `minutes` | sahifa 0–1000, daqiqa 0–600, bo‘sh qayd yo‘q |

Statistika va maqsad progressi shu ikki jadvaldan Toshkent vaqti bo‘yicha hisoblanadi
(`services/reading_stats.py`): hafta — dushanbadan, davr kaliti — `2026-W48`, `2026-11`, `2026`.

### Gamifikatsiya (Sprint 4)

| Jadval | Vazifasi | Idempotentlik |
|---|---|---|
| `xp_events` | XP ledgeri | UNIQUE `idempotency_key` |
| `goal_completions` | Marra davr bo‘yicha bajarilgani | UNIQUE(user, period, unit, period_key) — marrani qayta qo‘yish mukofotni qaytarmaydi |
| `user_achievements` | Ochilgan yutuqlar | PK(user, code) |
| `daily_task_completions` | Kunlik vazifalar | PK(user, day, task) |
| `purchases` | Do‘kon xaridlari | PK(user, item) |

`shelf_entries.verified` — tugatish o‘qish dalili bilanmi (mukofot va marra uchun). `users`ga
`reminder_time`, `last_reminder_on`, `bot_blocked_at`, `profile_frame`, `profile_badge` qo‘shildi.

### Hamjamiyat (Sprint 5)

| Jadval | Vazifasi | Cheklovlar |
|---|---|---|
| `reviews` | Ommaviy sharhlar | UNIQUE(user, book), holat `published`/`hidden`, hisoblagichlar ≥ 0 |
| `review_votes` | «Foydali» ovozlar | PK(review, user) |
| `reports` | Shikoyatlar va moderatsiya | UNIQUE(reporter, target), holat `open`/`resolved`/`dismissed` |
| `quiz_questions` | Savollar bazasi | 4 ta variant (CHECK), to‘g‘ri indeks 0–3 |
| `quiz_attempts` | Urinishlar va javoblar | UNIQUE(user, quiz_key) — bitta viktorina, bitta urinish |
| `clubs`, `club_members` | Klublar va a’zolik | Guruh havolasi faqat `https://t.me/` |
| `marathons`, `marathon_participants` | Marafonlar | sanalar tartibi, mukofot 0–1000 |

`users`ga `referral_code` (UNIQUE), `referred_by_id`, `referral_rewarded_at` qo‘shildi.

### AI tavsiyalari (Sprint 6)

| Jadval | Vazifasi | Cheklovlar |
|---|---|---|
| `recommendation_requests` | So‘rov: javoblar (JSONB), provayder (`anthropic`/`rules`), model, kechikish, zaxira sababi | indeks (user, created_at DESC) — kunlik AI limiti va tarix uchun |
| `recommendation_items` | Tavsiya qilingan kitoblar va sabablar | PK(request, position); kitob o‘chirilsa — CASCADE |

### Admin (Sprint 8)

| Jadval | Vazifasi | Cheklovlar |
|---|---|---|
| `broadcasts` | Ommaviy xabarlar navbati: matn, holat, `cursor_user_id` (to‘xtasa — davom etadi), hisoblagichlar | holat ro‘yxati, matn 1–4096, hisoblagichlar ≥ 0, faol xabarlar uchun qisman indeks |

### Muhim cheklovlar

| Cheklov | Maqsadi |
|---|---|
| `uq_users_telegram_id` | Bir Telegram hisobi — bitta foydalanuvchi (poygaga chidamli `INSERT … ON CONFLICT`) |
| `ck_users_coin_balance_non_negative` | Balans hech qachon manfiy bo‘lmaydi |
| `uq_coin_transactions_idempotency_key` | Bir mukofot ikki marta berilmaydi |
| `uq_reading_goals_active_user_period_unit` (partial, `WHERE is_active`) | Bir davr va birlikda bitta faol maqsad |
| `ON DELETE CASCADE` (users → bog‘liq jadvallar) | Hisob o‘chirilganda shaxsiy ma’lumot qolmaydi |
| `ON DELETE SET NULL` (`actor_id`) | Audit izi admin o‘chirilsa ham saqlanadi |
| `ck_book_sources_file_requires_license` | Fayl manbasi litsenziya izohisiz saqlanmaydi |
| `ck_books_cover_https`, `ck_book_sources_url_https` | Faqat xavfsiz havolalar |
| `ON DELETE RESTRICT` (book_authors/book_categories → authors/categories) | Kitobi bor muallif yoki janrni tasodifan o‘chirib bo‘lmaydi |

## Rejalashtirilgan jadvallar

| Sprint | Jadvallar |
|---|---|
| Keyingi | `editions` (bir asarning turli nashrlari: til, nashriyot, ISBN), `feature_flags` |

Har bir yangi jadval alohida Alembic migratsiyasi bilan qo‘shiladi; testlar migratsiyadan keyin
model va sxema o‘rtasida farq yo‘qligini tekshiradi (`test_migrations_match_models`).
