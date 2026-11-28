# MARIFA — Arxitektura

> Hujjat holati: Sprint 2 yakuni (2026-yil 28-noyabr). Keyingi sprintlarda yangilanib boriladi.

## 1. Mahsulot tahlili

MARIFA — kitob qidirish boti emas, balki **kitobxonlik odatini shakllantiruvchi platforma**.
Shu sababli asosiy qiymat uch ustunga tayanadi:

1. **Kashf etish** — kutubxona, qidiruv, shaxsiy tavsiyalar.
2. **Odat** — javon, marralar, statistika, eslatmalar.
3. **Rag‘bat va hamjamiyat** — Kitob tangalari, yutuqlar, reyting, klublar.

Hammasi birinchi navbatda Telegram ichida ishlaydi: tezkor amallar — botda, boy interfeys
(katalog, grafiklar, profil, admin) — Telegram Mini App’da. Ikkalasi bitta backend va bitta
ma’lumotlar bazasidan foydalanadi, shuning uchun botda qilingan o‘zgarish Mini App’da darhol
ko‘rinadi va aksincha.

### CTO sifatida qabul qilingan qarorlar

| Qaror | Sabab |
|---|---|
| **Onboarding’da maxfiylik tanlovi** (ommaviy / yopiq profil) | Reyting va hamjamiyat — foydalanuvchining ochiq roziligi bilan. Shaxsga doir ma’lumotlar to‘g‘risidagi qonun talablariga mos. |
| **Hisobni o‘chirish huquqi** + anonim “tombstone” | Foydalanuvchi o‘z ma’lumotlarini butunlay o‘chira oladi; HMAC izi esa bonusni qayta-qayta olishning oldini oladi. |
| **Tangalar — append-only ledger** | Har bir tranzaksiya o‘zgarmas yozuv, `idempotency_key` UNIQUE — takroriy mukofot texnik jihatdan imkonsiz. |
| **Bitta ekran — bitta xabar** (callback’da xabar tahrirlanadi) | Chat toza qoladi, interfeys ilovaga o‘xshab ishlaydi. |
| **Lotin + kirill qidiruvi, xatolarga chidamli** | O‘zbek kitoblarining katta qismi kirill yozuvida; foydalanuvchilar o‘/g‘ ni turlicha yozadi (‘ ' ` yoki umuman yozmaydi). |
| **Huquqiy kontent modeli** | Fayl manbasini faqat litsenziya izohi bilan saqlash mumkin — import tekshiruvi va DB CHECK constraint bilan majburlanadi. |
| **Mashhurlik — faqat real ko‘rishlardan** | “Eng mashhurlari” va “Trenddagi” kitob sahifasini ochgan noyob kitobxonlarga tayanadi; ma’lumot bo‘lmasa — bo‘sh holat, soxta reyting emas. |
| **Erkin matn = qidiruv** | Kitobxon tugma izlamaydi: nomni yozadi va natijani oladi. |
| **Muqova — havola ko‘rinishi sifatida** | Xabar matnli bo‘lib qoladi va navigatsiyada tahrirlanaveradi (rasm ↔ matn almashtirish muammosi yo‘q). |
| **Shaxsiy yozishmalar hozircha yo‘q** | Moderatsiya va xavfsizlik mexanizmlarisiz ochilmaydi; hamjamiyat ommaviy sharh va klublar orqali boshlanadi. |
| **Premium obuna — keyinroq** | Avval asosiy qiymat va foydalanuvchilarning qaytib kelishi isbotlanadi, keyin monetizatsiya. |
| **Modulli monolit** | Kichik jamoa uchun eng tez va ishonchli yo‘l: bitta tranzaksiya, bitta deploy; modullar chegarasi aniq — kerak bo‘lsa keyin ajratiladi. |

## 2. Umumiy sxema

```mermaid
flowchart LR
    U[Kitobxon] -->|xabar, tugmalar| TG[Telegram]
    TG <-->|Bot API| BOT[Bot jarayoni<br/>aiogram 3]
    U -->|Mini App| MA[Mini App<br/>React + TS]
    MA -->|HTTPS · Authorization: tma initData| API[API jarayoni<br/>FastAPI]
    ADM[Admin] -->|Mini App /admin · RBAC| API

    subgraph Backend [Python paketi: marifa]
        BOT --> SVC[services/<br/>biznes-mantiq]
        API --> SVC
        WRK[Worker<br/>Sprint 4+] --> SVC
        SVC --> CORE[core/<br/>sof domen qoidalari]
    end

    SVC --> PG[(PostgreSQL)]
    BOT --> RD[(Redis<br/>FSM, rate limit)]
    API --> RD
    SVC -->|faqat server, kalit .env’da| AI[AI provayder adapteri<br/>Claude · qoidaviy zaxira]
```

### Qatlamlar

| Qatlam | Vazifasi | Qoida |
|---|---|---|
| `core/` | Enumlar, iqtisodiyot, maqsad shablonlari, darajalar, validatsiya | I/O yo‘q, sof funksiyalar — oson test qilinadi |
| `db/` | SQLAlchemy modellari, sessiya fabrikasi | Faqat sxema; biznes-mantiq yo‘q |
| `services/` | Use-case’lar: ro‘yxatga olish, onboarding, tangalar, maqsadlar, statistika | Bot ham, API ham shu qatlamni chaqiradi |
| `bot/` | Telegram taqdimoti: handlerlar, klaviaturalar, ekranlar, matnlar | Handler yupqa; ekranlar (`views/`) sof funksiyalar |
| `api/` | HTTP taqdimoti: routerlar, sxemalar, initData autentifikatsiyasi | Hech qachon frontend yuborgan ID’ga ishonmaydi |
| `infra/` | Redis, rate limiting; keyin — fayl saqlash | Interfeys orqali almashtiriladi |
| `services/recommender/` | `Recommender` protokoli: `ClaudeRecommender`, `RuleBasedRecommender` | Provayder almashtiriladi; AI javobi katalog nomzodlari bilan tekshiriladi |

### So‘rovning hayot sikli (bot)

```
Update → UserContext → Throttling (rate limit) → DbSession (tranzaksiya)
       → UserMiddleware (topish/yaratish, bloklash, faqat shaxsiy chat)
       → Router: errors → start → onboarding → admin → menu → profile → coins → settings → fallback
       → CallbackAnswerMiddleware (har bir tugma javob oladi)
       → commit / rollback
```

`fallback` routeri sabab hech bir xabar yoki tugma javobsiz qolmaydi.

## 3. Texnologiyalar

| Soha | Tanlov | Nega |
|---|---|---|
| Til | Python 3.13 | Aiogram/FastAPI ekotizimi, tez ishlab chiqish |
| Bot | aiogram 3 | Async, FSM, middleware, tiplangan CallbackData |
| API | FastAPI | Async, Pydantic validatsiya, OpenAPI |
| DB | PostgreSQL 16 | Tranzaksiyalar, CHECK/partial index, JSONB, `pg_trgm` trigram qidiruvi (xatolarga chidamli) |
| ORM / migratsiya | SQLAlchemy 2 (async) + Alembic | Parametrlangan so‘rovlar (SQL injection’dan himoya), versiyalangan sxema |
| Kesh / holat | Redis | FSM holatlari, rate limit, keyin — reyting keshi va navbatlar |
| Frontend | React 19 + TypeScript + Tailwind 4 + Framer Motion, Vite, TanStack Query | Telegram Mini App uchun premium “Liquid Glass” interfeysi |
| Paket boshqaruvi | uv (`uv.lock`) | Takrorlanuvchan, tez o‘rnatish |
| Sifat | ruff, pytest, GitHub Actions | Har bir push’da lint + testlar haqiqiy PostgreSQL’da |
| Deploy | Docker Compose | Bitta buyruq bilan Postgres + Redis + migratsiya + bot + API |
| Log | structlog | Dev’da o‘qiladigan, prod’da JSON loglar; `user_id` kontekstda |

## 4. Papkalar tuzilmasi

```
tg-bot/
├── README.md
├── docker-compose.yml          # postgres, redis, migrate, bot, api
├── Makefile                    # install / lint / test / migrate / seed / import / bot / api / up
├── .env.example                # barcha sozlamalar namunasi (.env — gitignore’da)
├── .github/workflows/ci.yml    # lint + testlar (PostgreSQL, Redis servislari bilan)
├── docs/
│   ├── ARCHITECTURE.md         # shu hujjat
│   ├── DATABASE.md             # sxema: joriy va rejalashtirilgan
│   ├── API.md                  # endpointlar
│   ├── CATALOG.md              # katalogni to‘ldirish va huquqiy manbalar qoidalari
│   └── ROADMAP.md              # sprintlar va hisobotlar
├── backend/
│   ├── pyproject.toml · uv.lock · alembic.ini · Dockerfile
│   ├── migrations/versions/    # Alembic migratsiyalari (seed’lar muzlatilgan)
│   ├── src/marifa/
│   │   ├── config.py           # pydantic-settings (.env)
│   │   ├── logging.py
│   │   ├── cli.py              # boshqaruv buyruqlari: import-catalog
│   │   ├── data/               # catalog_seed.json, quiz_seed.json — boshlang‘ich kontent
│   │   ├── core/               # enums, economy, goals, levels, validation, security, text_search, isbn
│   │   ├── db/                 # base.py, session.py, models/ (user, goal, coin, audit, category, catalog)
│   │   ├── services/           # users, onboarding, coins, goals, audit, stats, catalog, catalog_import, shelf, reading_stats, events, rewards, xp, achievements, daily_tasks, shop, reviews, leaderboard, quiz, clubs, referral, readers
│   │   ├── infra/              # ratelimit (Redis / xotira)
│   │   ├── bot/
│   │   │   ├── app.py          # Bot + Dispatcher yig‘ish, polling
│   │   │   ├── texts.py        # BARCHA o‘zbekcha matnlar
│   │   │   ├── callbacks.py    # tiplangan callback ma’lumotlari
│   │   │   ├── states.py       # FSM holatlari
│   │   │   ├── ui.py           # ekranni ko‘rsatish (tahrirlash / yangi xabar, muqova)
│   │   │   ├── nav.py          # “Orqaga” manbasini callback ichida kodlash
│   │   │   ├── scheduler.py    # fon vazifalari: o‘qish eslatmalari
│   │   │   ├── handlers/       # start, onboarding, menu, library, shelf, reading_log, stats, goals, achievements, readers, reviews, quiz, moderation, search, profile, coins, settings, admin, fallback, errors
│   │   │   ├── keyboards/      # umumiy va qayta ishlatiladigan tanlov klaviaturalari
│   │   │   ├── middlewares/    # throttling, db, user
│   │   │   ├── filters/        # OnboardedFilter, RoleFilter (RBAC)
│   │   │   └── views/          # sof ekran funksiyalari va formatlash
│   │   └── api/
│   │       ├── app.py          # FastAPI ilovasi
│   │       ├── telegram_auth.py# initData HMAC tekshiruvi
│   │       ├── deps.py         # sessiya, joriy foydalanuvchi, require_role
│   │       ├── schemas.py
│   │       └── routers/        # health, me, catalog, admin
│   └── tests/                  # 221 ta test: unit, servis (PostgreSQL), bot e2e, API
└── miniapp/                    # Telegram Mini App: React + TS + Tailwind + Framer Motion (src/pages, src/ui, src/api)
```

## 5. Bot ↔ Mini App integratsiyasi

* **Bitta haqiqat manbai.** Bot ham, API ham `services/` orqali bitta PostgreSQL bilan ishlaydi.
* **Autentifikatsiya.** Mini App har so‘rovda `Authorization: tma <initData>` yuboradi. Server
  [Telegram algoritmi](https://core.telegram.org/bots/webapps#validating-data-received-via-the-mini-app)
  bo‘yicha HMAC-SHA256 imzoni `hmac.compare_digest` bilan tekshiradi, `auth_date` muddatini
  (standart 24 soat) va kelajak sanani rad etadi. Foydalanuvchi faqat imzolangan `user` maydonidan
  aniqlanadi. Sessiya cookie’lari yo‘q — har so‘rov o‘z-o‘zidan tasdiqlanadi (CSRF xavfi yo‘q).
* **Ochish.** `MINIAPP_URL` berilsa, bot ishga tushganda chat menyu tugmasini (`MenuButtonWebApp`)
  o‘rnatadi va bosh menyuga «📱 Ilovani ochish» (`web_app`) tugmasini qo‘shadi. `startapp`
  parametri orqali chuqur havolalar: `book_123` (kitob sahifasi), `recommend`, `stats`.
* **Yetkazib berish.** Mini App API bilan **bir domenda** `/app/` ostida beriladi (FastAPI
  `StaticFiles`, `MINIAPP_DIR`): CORS kerak emas, CSP `connect-src 'self'`. Vite fayl nomlariga hash
  qo‘shadi — `assets/` bir yilga keshlanadi, `index.html` esa har safar tekshiriladi (`no-cache`).
* **Mukofotlar.** Mini App’dagi amallar (o‘qish qaydi, kitobni tugatish) bot bilan bir xil
  `rewards.process` orqali o‘tadi; API javobidagi `notices` ilovada xabar (toast) va haptika bilan
  ko‘rsatiladi.
* **Shartnoma.** `miniapp/openapi.json` (API sxemasi) → `openapi-typescript` → `schema.d.ts`.
  Backend testi sxema eskirmaganini tekshiradi (`make openapi` bilan yangilanadi).
* **Admin.** Admin panel — Mini App ichidagi alohida, kod bo‘yicha ajratilgan (`/admin`) bo‘lim;
  har bir admin endpoint serverda `require_role(...)` bilan tekshiriladi. Frontend’dagi yashirish —
  faqat qulaylik, himoya emas.

## 6. Xavfsizlik strategiyasi

| Tahdid | Himoya | Holat |
|---|---|---|
| SQL injection | Faqat SQLAlchemy parametrlangan so‘rovlari, xom SQL’da foydalanuvchi qiymati yo‘q; qidiruvda `%`/`_` ekranlanadi | ✅ |
| Flood / spam | Bot va API’da foydalanuvchi bo‘yicha fixed-window rate limit (Redis), oshsa — e’tiborsiz / `429` | ✅ |
| Soxta Mini App foydalanuvchisi | initData HMAC + muddat tekshiruvi | ✅ |
| Huquqsiz admin kirishi | RBAC (`user < moderator < admin < superadmin`), bot va API’da server tomonida | ✅ |
| Takroriy / poyga mukofotlari | `SELECT … FOR UPDATE` + UNIQUE `idempotency_key` + `CHECK (balance >= 0)` | ✅ |
| XSS / HTML in’ektsiya botda | Foydalanuvchi kiritgan har qanday matn `html.escape` qilinadi | ✅ |
| Input validatsiya | Ism, raqam, janr soni, maqsad chegaralari — `core/validation.py`, `core/goals.py` | ✅ |
| Maxfiy kalitlar oshkor bo‘lishi | Faqat `.env` / muhit o‘zgaruvchilari, `SecretStr`, `.gitignore` | ✅ |
| Shaxsiy ma’lumotlar | Rozilik asosidagi ommaviylik, hisobni o‘chirish, tombstone’da faqat HMAC | ✅ |
| Audit | Rollar, tanga tuzatishlari, hisob o‘chirilishi — `audit_logs` | ✅ |
| Xatolar | Global handler: log + xushmuomala xabar; ichki tafsilot foydalanuvchiga ko‘rsatilmaydi | ✅ |
| Guruhlarda suiiste’mol | Bot faqat shaxsiy chatlarda javob beradi | ✅ |
| Ruxsatsiz kontent | Fayl manbasi litsenziya izohisiz saqlanmaydi; havolalar faqat `https` (DB CHECK) | ✅ |
| Boshqa foydalanuvchi ma’lumotiga kirish | Qidiruv natijalari faqat egasiga ochiladi; ID bo‘yicha boshqasini ochib bo‘lmaydi | ✅ |
| AI kaliti va xarajati | Kalit faqat serverda (`SecretStr`), kunlik limit, AI faqat katalogdagi nomzodlardan tanlaydi (ID tekshiruvi), rad etish/xatoda qoidaviy zaxira | ✅ |
| Kontent moderatsiyasi, shikoyatlar | Spam filtri, kunlik limit, 3 shikoyatda avtomatik yashirish, `/moderation` navbati, audit | ✅ |
| Zaxira nusxalar | Har 24 soatda `pg_dump` (o‘qilishi tekshiriladi), saqlash muddati, tasdiq bilan tiklash, tiklash mashqi | ✅ |
| Mini App sahifasi | Qat’iy CSP (skript — faqat o‘zimiz va telegram.org), `frame-ancestors` — faqat Telegram, frontendda maxfiy kalit yo‘q (test) | ✅ |
| Xatolarni kuzatish | Sentry (ixtiyoriy `SENTRY_DSN`); sarlavhalar, cookie, so‘rov tanasi va foydalanuvchi ma’lumoti yuborilmaydi | ✅ |
| Admin amallari | Server tomonida RBAC, o‘ziga/yuqori rolga amal taqiqlangan, tanga tuzatishda `Idempotency-Key`, har amal auditda | ✅ |
| Webhook | `X-Telegram-Bot-Api-Secret-Token` (`compare_digest`), noto‘g‘ri — 401; HTTPS faqat Caddy orqali | ✅ |
| Transport | Caddy: avtomatik HTTPS, HSTS; PostgreSQL va Redis tashqariga yopiq | ✅ |

## 7. Kitob tangalari iqtisodiyoti

* **Ledger.** `coin_transactions` — o‘zgarmas yozuvlar; `users.coin_balance` — tezkor kesh,
  har yozuvda `balance_after` saqlanadi (audit uchun qayta hisoblash mumkin).
* **Idempotentlik kalitlari.** Har bir mukofot turi o‘z kaliti bilan:
  `signup_bonus:<tg_id>`, `book_finished:<user>:<book>`, `goal:<goal_id>:<2027-W05>`,
  `admin:<admin_id>:<request_id>`. Bir xil kalit ikkinchi marta yozilmaydi.
* **Inflatsiyaga qarshi.** Kunlik ishlab topish chegarasi (Sprint 4), mukofotlar faqat
  tekshiriladigan harakat uchun (masalan, sharh — minimal uzunlik va moderatsiyadan keyin).
* **Firibgarlikka qarshi.** Hisobni o‘chirib qayta ochish bonus bermaydi; admin tuzatishlari
  chegaralangan (10 000) va izoh majburiy; barcha admin amallari audit jurnalida.
* **Shaffoflik.** Foydalanuvchiga tangalar real pul emasligi, naqd pulga almashtirilmasligi va
  qoidalar “📘 Qoidalar” bo‘limida aniq ko‘rsatiladi.

## 7.1. AI tavsiyachi oqimi

```mermaid
flowchart LR
    Q[5 savol javoblari] --> C[Nomzodlar: javondagi kitoblarsiz,<br/>≤400 ta, qoidaviy ball]
    C --> L{AI sozlanganmi va<br/>kunlik limit qoldimi?}
    L -->|ha| AI[Claude: top-25 nomzod →<br/>strukturali JSON]
    L -->|yo‘q| R[Qoidaviy tavsiyachi]
    AI -->|ID tekshiruvi, takrorlar olib tashlanadi| V[3–5 kitob + sabab]
    AI -->|rad etish / xato / vaqt| R
    R --> V
    V --> J[(recommendation_requests<br/>recommendation_items)]
```

* Model `AI_MODEL` (standart `claude-opus-5-5`), strukturali chiqish Pydantic sxemasi bilan.
  Sabablar o‘zbek lotin tipografiyasiga keltiriladi (‘ va ’).
* Prompt’da foydalanuvchi ma’lumoti faqat ma’lumot sifatida (`<reader_answers>`,
  `<candidates>` teglari) beriladi; javobdan faqat nomzodlar ro‘yxatidagi ID’lar olinadi.

## 8. Mualliflik huquqi siyosati

* Kitob kartochkasi — metama’lumot (nomi, muallif, o‘z tavsifimiz, muqova) va **qonuniy manbalar**.
* Manba turlari (`book_sources.kind`): `public_domain_file` (jamoat mulki), `licensed_file`
  (huquq egasi ruxsati), `read_online` (rasmiy onlayn o‘qish), `buy` (do‘kon yoki nashriyot).
* Fayl manbasi `license_note`siz saqlanmaydi — import tekshiruvi va DB CHECK constraint.
* Boshlang‘ich katalogda havola va fayl yo‘q: har bir manba alohida tekshirilib qo‘shiladi
  ([CATALOG.md](CATALOG.md)).
* Iqtiboslar (keyingi sprintlar) — qisqa parchalar, muallif va manba ko‘rsatilgan holda.
* Huquq egasi shikoyati bo‘yicha manbani tezkor o‘chirish — `is_active` (admin panel, Sprint 8).
