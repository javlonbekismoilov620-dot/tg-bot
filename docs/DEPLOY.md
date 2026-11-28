# Production’ga chiqarish (deploy) qo‘llanmasi

MARIFA bitta serverda Docker Compose bilan ishlaydi:

```
Internet ──443──▶ Caddy (HTTPS, Let’s Encrypt)
                   ├── /telegram/*  ──▶ bot  (aiogram, webhook, :8080)
                   └── /, /app/, /api ─▶ api  (FastAPI + Mini App, :8000)
bot, api ──▶ PostgreSQL 16 (tashqariga yopiq) · Redis 7 (FSM, rate limit)
backup ──▶ har 24 soatda pg_dump → ./backups (14 kun saqlanadi)
```

## 1. Talablar

* Linux server: 2 vCPU, 2–4 GB RAM, 20 GB disk (boshlash uchun yetarli).
* Docker Engine 24+ va Docker Compose v2.24+ (`docker compose version`).
* Domen (masalan, `app.marifa.uz`) — DNS **A** yozuvi server IP manziliga.
* 80 va 443 portlar ochiq (Let’s Encrypt sertifikati uchun).

## 2. Telegram sozlamalari

1. @BotFather → `/newbot` → token (`BOT_TOKEN`).
2. Ixtiyoriy: @BotFather → `/setuserpic`, `/setabouttext` — bot tavsifi ishga tushganda o‘zi
   o‘rnatiladi (o‘zbek tilida).
3. Mini App menyu tugmasi va «📱 Ilovani ochish» bot tomonidan avtomatik o‘rnatiladi
   (`MINIAPP_URL` = `https://<DOMAIN>/app/`). To‘g‘ridan-to‘g‘ri havola kerak bo‘lsa:
   @BotFather → `/newapp` → URL `https://<DOMAIN>/app/` (havola: `t.me/<bot>/<app>?startapp=book_12`).

## 3. Sozlash

```bash
git clone <repo> marifa && cd marifa
cp .env.example .env
```

`.env`da majburiy:

| O‘zgaruvchi | Qiymat |
|---|---|
| `BOT_TOKEN` | @BotFather tokeni |
| `ADMIN_IDS` | Sizning Telegram ID’ingiz (superadmin) |
| `SECRET_KEY` | `python -c "import secrets; print(secrets.token_urlsafe(48))"` |
| `POSTGRES_PASSWORD` | Kuchli parol (va `DATABASE_URL`dagi parol — lokal ishga tushirish uchun) |
| `DOMAIN` | `app.marifa.uz` |
| `WEBHOOK_SECRET` | `python -c "import secrets; print(secrets.token_urlsafe(32))"` |

Ixtiyoriy: `AI_PROVIDER=anthropic` + `ANTHROPIC_API_KEY` (AI tavsiyalar; kalitsiz ham qoidaviy
tavsiyalar ishlaydi), `SENTRY_DSN`, `SUPPORT_USERNAME`, `API_WORKERS`, `BACKUP_RETENTION_DAYS`.

> `.env` hech qachon git’ga qo‘shilmaydi (`.gitignore`). Server’da `chmod 600 .env`.

## 4. Ishga tushirish

```bash
make prod-up        # = docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d --build
make prod-logs
```

Birinchi ishga tushishda: migratsiyalar, boshlang‘ich katalog va viktorina savollari avtomatik
yuklanadi (`migrate` xizmati), Caddy sertifikat oladi, bot webhook’ni o‘rnatadi.

## 5. Tekshiruv ro‘yxati (har deploy’dan keyin)

- [ ] `curl https://<DOMAIN>/health/ready` → `{"status":"ok","database":"ok"}`
- [ ] `curl -I https://<DOMAIN>/app/` → `200`, `content-security-policy` sarlavhasi bor
- [ ] `curl -X POST https://<DOMAIN>/telegram/webhook` → `401` (maxfiy tokensiz rad etiladi)
- [ ] `docker compose ... ps` — barcha xizmatlar `healthy` / `running`, `migrate` — `exited (0)`
- [ ] Botga `/start` — javob keladi; ro‘yxatdan o‘tish oxirigacha ishlaydi
- [ ] Bosh menyuda «📱 Ilovani ochish» → Mini App ochiladi, ma’lumotlar ko‘rinadi
- [ ] `/admin` (superadmin) — statistika; Mini App → Profil → «Admin panel»
- [ ] `ls backups/` — bugungi zaxira nusxa bor
- [ ] Sentry ulangan bo‘lsa — sinov xatosi kelmoqda (ixtiyoriy)

## 6. Yangilash va orqaga qaytarish

```bash
git pull
make backup         # yangilashdan oldin zaxira nusxa
make prod-up        # yangi image, migratsiyalar avtomatik
```

Orqaga qaytarish: oldingi commit’ga `git checkout <commit>` → `make prod-up`. Migratsiya
qaytarilishi kerak bo‘lsa: `docker compose ... run --rm migrate alembic downgrade <revision>`
(avval zaxira nusxa!).

## 7. Zaxira nusxalar va tiklash

* Avtomatik: `backup` xizmati har 24 soatda `pg_dump` (custom format) → `./backups`, nusxaning
  o‘qilishi tekshiriladi, `BACKUP_RETENTION_DAYS` kundan eskilari o‘chiriladi.
* Qo‘lda: `make backup`.
* Tiklash (joriy ma’lumotlar almashtiriladi!): `make restore f=backups/marifa-YYYYMMDD-HHMMSS.dump`
  — bot va API to‘xtatiladi, baza bitta tranzaksiyada tiklanadi, xizmatlar qayta ishga tushadi.
* **Server tashqarisiga nusxa** (majburiy tavsiya): `./backups`ni har kuni boshqa joyga ko‘chiring
  (masalan, `rclone` bilan obyekt saqlash xizmatiga). Server yo‘qolsa — faqat tashqi nusxa qutqaradi.
* **Tiklash mashqi** — oyiga bir marta: nusxani alohida bazaga tiklab, foydalanuvchilar, kitoblar va
  tranzaksiyalar sonini solishtiring (Sprint 9’da mashq qilingan — natijalar mos keldi).

## 8. Monitoring

| Nima | Qayerda |
|---|---|
| Jarayon tirikligi | `GET /health`, `GET /health/ready` (DB), bot: `GET /telegram/health` |
| Loglar | `make prod-logs` — JSON (structlog); Caddy kirish loglari JSON |
| Xatolar | Sentry (`SENTRY_DSN`) — shaxsiy ma’lumotsiz |
| Biznes ko‘rsatkichlari | `/admin` (bot) yoki Mini App admin paneli |
| Telegram webhook holati | `curl https://api.telegram.org/bot<TOKEN>/getWebhookInfo` (`pending_update_count`, `last_error_message`) |

## 9. Xavfsizlik ro‘yxati

- [ ] `.env` — faqat serverda, `chmod 600`; tokenlar repozitoriyada yo‘q
- [ ] PostgreSQL va Redis tashqariga ochilmagan (prod compose’da portlar yo‘q)
- [ ] Webhook faqat `WEBHOOK_SECRET` bilan qabul qilinadi
- [ ] HTTPS (HSTS), Mini App’da qat’iy CSP
- [ ] `ADMIN_IDS`da faqat ishonchli odamlar; boshqa rollar Mini App admin panelidan beriladi va
      audit jurnalida ko‘rinadi
- [ ] Server: SSH kalit bilan kirish, parol bilan kirish o‘chiq, avtomatik xavfsizlik yangilanishlari
- [ ] Zaxira nusxalar server tashqarisida ham bor

## 10. Yuklama testi

```bash
make loadtest url=https://<DOMAIN>
```

Lokal o‘lchov (bitta API jarayoni, 20 parallel mijoz, katalog endpointlari): ~200 so‘rov/s,
p95 ≈ 140 ms, xato yo‘q. Production’da `API_WORKERS` bilan gorizontal kengaytiriladi.
