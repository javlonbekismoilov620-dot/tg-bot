# MARIFA — Arxitektura

> Hujjat holati: Sprint 1 yakuni (2026-yil 28-noyabr). Keyingi sprintlarda yangilanib boriladi.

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
| **Lotin + kirill qidiruvi** (Sprint 2) | O‘zbek kitoblarining katta qismi kirill yozuvida nashr etilgan. |
| **Huquqiy kontent modeli** (Sprint 2) | Faylni faqat litsenziya turi ko‘rsatilganda e’lon qilish mumkin — bu DB constraint bilan majburlanadi. |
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
    SVC -.->|Sprint 6| AI[AI provider adapteri]
```

### Qatlamlar

| Qatlam | Vazifasi | Qoida |
|---|---|---|
| `core/` | Enumlar, iqtisodiyot, maqsad shablonlari, darajalar, validatsiya | I/O yo‘q, sof funksiyalar — oson test qilinadi |
| `db/` | SQLAlchemy modellari, sessiya fabrikasi | Faqat sxema; biznes-mantiq yo‘q |
| `services/` | Use-case’lar: ro‘yxatga olish, onboarding, tangalar, maqsadlar, statistika | Bot ham, API ham shu qatlamni chaqiradi |
| `bot/` | Telegram taqdimoti: handlerlar, klaviaturalar, ekranlar, matnlar | Handler yupqa; ekranlar (`views/`) sof funksiyalar |
| `api/` | HTTP taqdimoti: routerlar, sxemalar, initData autentifikatsiyasi | Hech qachon frontend yuborgan ID’ga ishonmaydi |
| `infra/` | Redis, rate limiting; keyin — fayl saqlash, AI providerlar | Interfeys orqali almashtiriladi |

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
| DB | PostgreSQL 16 | Tranzaksiyalar, CHECK/partial index, JSONB, to‘liq matnli qidiruv (Sprint 2) |
| ORM / migratsiya | SQLAlchemy 2 (async) + Alembic | Parametrlangan so‘rovlar (SQL injection’dan himoya), versiyalangan sxema |
| Kesh / holat | Redis | FSM holatlari, rate limit, keyin — reyting keshi va navbatlar |
| Frontend (Sprint 7) | React + TypeScript + Tailwind + Framer Motion | Telegram Mini App uchun premium “Liquid Glass” interfeysi |
| Paket boshqaruvi | uv (`uv.lock`) | Takrorlanuvchan, tez o‘rnatish |
| Sifat | ruff, pytest, GitHub Actions | Har bir push’da lint + testlar haqiqiy PostgreSQL’da |
| Deploy | Docker Compose | Bitta buyruq bilan Postgres + Redis + migratsiya + bot + API |
| Log | structlog | Dev’da o‘qiladigan, prod’da JSON loglar; `user_id` kontekstda |

## 4. Papkalar tuzilmasi

```
tg-bot/
├── README.md
├── docker-compose.yml          # postgres, redis, migrate, bot, api
├── Makefile                    # install / lint / test / migrate / bot / api / up
├── .env.example                # barcha sozlamalar namunasi (.env — gitignore’da)
├── .github/workflows/ci.yml    # lint + testlar (PostgreSQL, Redis servislari bilan)
├── docs/
│   ├── ARCHITECTURE.md         # shu hujjat
│   ├── DATABASE.md             # sxema: joriy va rejalashtirilgan
│   ├── API.md                  # endpointlar
│   └── ROADMAP.md              # sprintlar va hisobotlar
├── backend/
│   ├── pyproject.toml · uv.lock · alembic.ini · Dockerfile
│   ├── migrations/versions/    # Alembic migratsiyalari (seed’lar muzlatilgan)
│   ├── src/marifa/
│   │   ├── config.py           # pydantic-settings (.env)
│   │   ├── logging.py
│   │   ├── core/               # enums, economy, catalog, goals, levels, validation, security
│   │   ├── db/                 # base.py, session.py, models/
│   │   ├── services/           # users, onboarding, coins, goals, audit, stats
│   │   ├── infra/              # ratelimit (Redis / xotira)
│   │   ├── bot/
│   │   │   ├── app.py          # Bot + Dispatcher yig‘ish, polling
│   │   │   ├── texts.py        # BARCHA o‘zbekcha matnlar
│   │   │   ├── callbacks.py    # tiplangan callback ma’lumotlari
│   │   │   ├── states.py       # FSM holatlari
│   │   │   ├── ui.py           # ekranni ko‘rsatish (tahrirlash / yangi xabar)
│   │   │   ├── handlers/       # start, onboarding, menu, profile, coins, settings, admin, fallback, errors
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
│   └── tests/                  # 92 ta test: unit, servis (PostgreSQL), bot e2e, API
└── miniapp/                    # (Sprint 7’da yaratiladi) React + TS + Tailwind + Framer Motion
```

## 5. Bot ↔ Mini App integratsiyasi

* **Bitta haqiqat manbai.** Bot ham, API ham `services/` orqali bitta PostgreSQL bilan ishlaydi.
* **Autentifikatsiya.** Mini App har so‘rovda `Authorization: tma <initData>` yuboradi. Server
  [Telegram algoritmi](https://core.telegram.org/bots/webapps#validating-data-received-via-the-mini-app)
  bo‘yicha HMAC-SHA256 imzoni `hmac.compare_digest` bilan tekshiradi, `auth_date` muddatini
  (standart 24 soat) va kelajak sanani rad etadi. Foydalanuvchi faqat imzolangan `user` maydonidan
  aniqlanadi. Sessiya cookie’lari yo‘q — har so‘rov o‘z-o‘zidan tasdiqlanadi (CSRF xavfi yo‘q).
* **Ochish.** Bot menyu tugmasi va inline `web_app` tugmalari Mini App’ni ochadi; `start_param`
  orqali chuqur havolalar (`book_123`, `club_7`) to‘g‘ridan-to‘g‘ri kerakli sahifaga olib boradi.
* **Bildirishnomalar.** Mini App’da sodir bo‘lgan muhim voqealar (yutuq ochildi, marra bajarildi)
  server tomonidagi bildirishnoma servisi orqali bot xabari sifatida yuboriladi.
* **Admin.** Admin panel — Mini App ichidagi alohida, kod bo‘yicha ajratilgan (`/admin`) bo‘lim;
  har bir admin endpoint serverda `require_role(...)` bilan tekshiriladi. Frontend’dagi yashirish —
  faqat qulaylik, himoya emas.

## 6. Xavfsizlik strategiyasi

| Tahdid | Himoya | Holat |
|---|---|---|
| SQL injection | Faqat SQLAlchemy parametrlangan so‘rovlari, xom SQL’da foydalanuvchi qiymati yo‘q | ✅ |
| Flood / spam | Foydalanuvchi bo‘yicha fixed-window rate limit (Redis), limitdan oshgan so‘rov qayta ishlanmaydi | ✅ |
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
| Kontent moderatsiyasi, shikoyatlar | `reports` jadvali, moderator navbati, avtomatik spam filtri | ⏳ Sprint 5 |
| Zaxira nusxalar | `pg_dump` cron + saqlash siyosati, tiklash mashqi | ⏳ Sprint 9 |
| Xatolarni kuzatish | Sentry (ixtiyoriy `SENTRY_DSN`) | ⏳ Sprint 8 |
| Webhook | `secret_token` sarlavhasi tekshiruvi | ⏳ Sprint 9 |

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

## 8. Mualliflik huquqi siyosati

* Kitob kartochkasi — metama’lumot (nomi, muallif, tavsif, muqova) va **manbalar** ro‘yxati.
* Manba turlari: `public_domain` (jamoat mulki), `licensed` (nashriyot ruxsati, shartnoma raqami
  bilan), `external_read` (rasmiy onlayn o‘qish), `buy` (do‘kon havolasi).
* Fayl (PDF/EPUB) faqat `public_domain` yoki `licensed` manba sifatida, admin litsenziya
  ma’lumotini to‘ldirgandagina e’lon qilinadi (DB CHECK constraint).
* Iqtiboslar — qisqa parchalar, muallif va manba ko‘rsatilgan holda, uzunligi cheklangan.
* Huquq egasi shikoyati bo‘yicha kontentni tezkor olib tashlash jarayoni (admin panel).
