# 📚 MARIFA

**O‘zbek kitobxonlari uchun premium raqamli ekotizim** — Telegram bot va Telegram Mini App.

Kutubxona va qidiruv, shaxsiy kitob javoni, marralar, 🪙 Kitob tangalari, yutuqlar, reyting,
AI tavsiyachi va kitobxonlar hamjamiyati — barchasi Telegram ichida, to‘liq o‘zbek tilida.

> Loyiha nomi konfiguratsiyadan o‘zgartiriladi: `.env` → `APP_NAME`.

## Holat

| Sprint | Mazmuni | Holat |
|---|---|---|
| 1 | Ishlaydigan bot, ro‘yxatdan o‘tish, profil, sozlamalar, tanga ledgeri, RBAC, API asosi | ✅ |
| 2 | Kutubxona (janrlar, to‘plamlar, mualliflar), xatolarga chidamli lotin/kirill qidiruvi, kitob sahifalari, huquqiy manbalar, boshlang‘ich katalog | ✅ |
| 3 | Shaxsiy javon, o‘qish jurnali, baholash, statistika va grafiklar | ✅ |
| 4 | Marralar, tanga iqtisodiyoti, XP, 10 yutuq, kunlik vazifalar, do‘kon, eslatmalar | ✅ |
| 5 | Reytinglar, sharhlar va moderatsiya, viktorinalar, klublar, marafonlar, referral | ✅ |
| 6 | AI kitob tavsiyachisi (Claude yoki kalitsiz qoidaviy), 5 savol, sabablar, kun kitobi | ✅ |
| 7 | Premium Telegram Mini App: “Liquid Glass” dizayn, 12 ta sahifa, Telegram mavzusiga moslashuv | ✅ |
| 8 | Mini App ichidagi RBAC admin panel, ommaviy xabarlar, API rate limit, Sentry | ✅ |
| 9 | Production: webhook (maxfiy token), HTTPS (Caddy), zaxira nusxa va tiklash, yuklama testi, deploy qo‘llanmasi | ✅ |

Batafsil: [docs/ROADMAP.md](docs/ROADMAP.md) (har bir sprint hisoboti shu yerda).

## Hujjatlar

* [Arxitektura](docs/ARCHITECTURE.md) — tizim sxemasi, texnologiyalar, papkalar, bot ↔ Mini App integratsiyasi, xavfsizlik, tanga iqtisodiyoti, mualliflik huquqi siyosati
* [Ma’lumotlar bazasi](docs/DATABASE.md) — joriy va rejalashtirilgan sxema
* [API](docs/API.md) — joriy va rejalashtirilgan endpointlar
* [Katalog](docs/CATALOG.md) — kitob qo‘shish, JSON formati, qonuniy manbalar qoidalari
* [Deploy](docs/DEPLOY.md) — production’ga chiqarish, tekshiruv ro‘yxati, zaxira nusxalar, monitoring
* [Yo‘l xaritasi](docs/ROADMAP.md) — sprintlar va hisobotlar

## Tez ishga tushirish

### 1. Bot yaratish
1. Telegram’da [@BotFather](https://t.me/BotFather) → `/newbot` → tokenni oling.
2. O‘zingizning Telegram ID’ingizni bilib oling (masalan, [@userinfobot](https://t.me/userinfobot)) — u admin bo‘ladi.

### 2. Sozlash
```bash
cp .env.example .env
# .env ichida to‘ldiring: BOT_TOKEN, ADMIN_IDS, SECRET_KEY, POSTGRES_PASSWORD (va DATABASE_URL’dagi parol)
python -c "import secrets; print(secrets.token_urlsafe(48))"   # SECRET_KEY uchun
```

### 3a. Docker bilan (tavsiya etiladi)

Production (HTTPS, webhook, zaxira nusxalar): `make prod-up` — batafsil [docs/DEPLOY.md](docs/DEPLOY.md).

```bash
docker compose up -d --build     # postgres + redis + migratsiya + katalog + bot + api
docker compose logs -f bot
```

### 3b. Lokal (Python 3.12+, [uv](https://docs.astral.sh/uv/), PostgreSQL 16, Redis)
```bash
make install       # bog‘liqliklar
make migrate       # sxema + janrlar
make seed          # boshlang‘ich katalog (42 muallif, 49 kitob)
make bot           # bot (polling)
make api           # API: http://localhost:8000/docs
```

Botga `/start` yuboring. Admin statistikasi: `/admin`; to‘liq admin panel — Mini App → Profil → «Admin panel» (rol: moderator/admin/superadmin, `ADMIN_IDS` — superadmin).

### 4. Telegram Mini App
```bash
make miniapp-install   # Node 22
make miniapp-build     # → miniapp/dist (API uni /app/ ostida beradi, MINIAPP_DIR)
make miniapp-dev       # lokal ishlab chiqish: http://localhost:5173/app/ (API’ga proksi)
```
Telegram’da ochish uchun ilova **HTTPS** manzilda bo‘lishi kerak (masalan, `https://app.marifa.uz/app/`):
`.env` → `MINIAPP_URL=...`. Bot ishga tushganda menyu tugmasini o‘zi o‘rnatadi va bosh menyuga
«📱 Ilovani ochish» tugmasi qo‘shiladi. Ixtiyoriy: @BotFather → `/newapp` orqali to‘g‘ridan-to‘g‘ri
havola (`t.me/<bot>/app?startapp=book_12`). Docker image Mini App’ni avtomatik yig‘adi. O‘z kitoblaringizni qo‘shish: [docs/CATALOG.md](docs/CATALOG.md).

## Testlar

Testlar haqiqiy PostgreSQL’da ishlaydi (sxema migratsiyalar orqali yaratiladi):

```bash
createdb marifa_test   # yoki: TEST_DATABASE_URL=postgresql+asyncpg://user:pass@host:5432/db
make lint
make test
```

Bot oqimlari Telegram serverisiz, foydalanuvchi kabi tugmalarni matni bo‘yicha bosib sinanadi
(`backend/tests/telegram_harness.py`).

## Muhit o‘zgaruvchilari

| O‘zgaruvchi | Majburiy | Tavsif |
|---|---|---|
| `BOT_TOKEN` | ✅ | @BotFather tokeni |
| `SECRET_KEY` | ✅ | Kamida 32 belgi; HMAC izlar uchun |
| `DATABASE_URL` | ✅ | `postgresql+asyncpg://…` |
| `ADMIN_IDS` | | Superadmin Telegram ID’lari (vergul bilan) |
| `REDIS_URL` | prod’da ✅ | FSM holatlari va rate limit; bo‘sh bo‘lsa — xotira (faqat dev) |
| `APP_NAME` | | Brend nomi (standart: `MARIFA`) |
| `SUPPORT_USERNAME` | | `/help`dagi aloqa |
| `TIMEZONE` | | Standart: `Asia/Tashkent` |
| `RATE_LIMIT_EVENTS`, `RATE_LIMIT_WINDOW_SECONDS` | | Standart: 10 soniyada 20 so‘rov |
| `INIT_DATA_TTL_SECONDS` | | Mini App initData muddati (standart: 24 soat) |
| `API_CORS_ORIGINS` | | Boshqa domendagi frontendlar (Mini App API bilan bir domenda — kerak emas) |
| `MINIAPP_URL` | | Mini App’ning HTTPS manzili — bot tugmalari uchun |
| `BOT_MODE`, `WEBHOOK_SECRET`, `WEBHOOK_BASE_URL` | prod’da ✅ | `webhook` rejimi: Telegram so‘rovlari maxfiy token bilan tekshiriladi |
| `DOMAIN`, `API_WORKERS`, `BACKUP_RETENTION_DAYS` | prod’da | Caddy domeni, API jarayonlari, zaxira nusxalar muddati |
| `MINIAPP_DIR` | | Yig‘ilgan Mini App (`miniapp/dist`); Docker’da avtomatik |
| `SENTRY_DSN`, `SENTRY_TRACES_SAMPLE_RATE` | | Xatolarni kuzatish (ixtiyoriy, shaxsiy ma’lumotsiz) |
| `API_RATE_LIMIT_REQUESTS`, `API_RATE_LIMIT_WINDOW_SECONDS` | | Foydalanuvchi bo‘yicha API chegarasi (standart: 60 soniyada 120) |
| `BOT_USERNAME` | | API’dagi taklif havolalari uchun |
| `AI_PROVIDER` | | `anthropic` yoki `none` (standart) — kalitsiz ham qoidaviy tavsiyalar ishlaydi |
| `ANTHROPIC_API_KEY` | AI uchun | Faqat serverda saqlanadi |
| `AI_MODEL`, `AI_TIMEOUT_SECONDS`, `AI_DAILY_LIMIT` | | Standart: `claude-opus-5-5`, 45 s, kuniga 10 ta AI tavsiya |
| `ENVIRONMENT`, `LOG_LEVEL`, `LOG_JSON` | | `production`da `/docs` o‘chadi; JSON loglar |

`.env` fayli `.gitignore`da — maxfiy kalitlar hech qachon repozitoriyaga tushmaydi.

## Mualliflik huquqi

MARIFA faqat qonuniy foydalanish mumkin bo‘lgan kontentni taqdim etadi: jamoat mulkidagi
asarlar, nashriyotlar ruxsat bergan fayllar, rasmiy o‘qish va xarid havolalari. Batafsil —
[arxitektura hujjatining 8-bo‘limi](docs/ARCHITECTURE.md#8-mualliflik-huquqi-siyosati).
