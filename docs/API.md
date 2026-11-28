# API (FastAPI)

Asosiy manzil: `/api/v1`. Autentifikatsiya: `Authorization: tma <Telegram.WebApp.initData>`.
Development rejimida interaktiv hujjat: `http://localhost:8000/docs` (production’da o‘chirilgan).

## Joriy endpointlar

| Metod | Yo‘l | Ruxsat | Tavsif |
|---|---|---|---|
| GET | `/health` | ochiq | Jarayon tirikligi |
| GET | `/health/ready` | ochiq | DB ulanishi tekshiruvi (503 — tayyor emas) |
| GET | `/api/v1/me` | foydalanuvchi | Profil: ism, daraja, tangalar, qiziqishlar, janrlar, maqsad, maxfiylik. Birinchi kirishda foydalanuvchi ro‘yxatga olinadi |
| GET | `/api/v1/categories` | ochiq | Faol janrlar va ulardagi kitoblar soni |
| GET | `/api/v1/books` | ochiq | `q` (qidiruv, lotin/kirill), `category`, `sort=new\|popular\|trending\|most_read\|top_rated`, `page`, `page_size ≤ 50` |
| GET | `/api/v1/books/{id}` | ochiq / foydalanuvchi | Kitob sahifasi; avtorizatsiya bo‘lsa ko‘rish qayd etiladi (noto‘g‘ri initData → 401) |
| GET | `/api/v1/authors` | ochiq | Mualliflar (alifbo bo‘yicha, kitoblar soni bilan) |
| GET | `/api/v1/authors/{id}` | ochiq | Muallif va uning kitoblari |
| GET | `/api/v1/shelf?section=` | foydalanuvchi | Javon bo‘limi (`reading`, `want`, `finished`, `later`, `favorites`) + bo‘limlar soni |
| PUT | `/api/v1/shelf/{book_id}` | foydalanuvchi | `status`, `is_favorite`, `rating` (1–5, tugatilganda), `note`; javobda `notices` — berilgan mukofotlar |
| DELETE | `/api/v1/shelf/{book_id}` | foydalanuvchi | Javondan olib tashlash |
| POST | `/api/v1/reading-logs` | foydalanuvchi | `book_id?`, `pages` (≤1000), `minutes` (≤600) |
| GET | `/api/v1/stats?range=week\|month\|year\|all` | foydalanuvchi | Statistika, grafik qatori, seriya, maqsadlar progressi |
| GET/POST | `/api/v1/goals` | foydalanuvchi | Faol marralar progressi; yangi marra `{period, unit, target}` |
| DELETE | `/api/v1/goals/{id}` | foydalanuvchi | Marrani arxivlash |
| GET | `/api/v1/achievements` | foydalanuvchi | 10 ta yutuq: progress va ochilgan sana |
| GET | `/api/v1/tasks/today` | foydalanuvchi | Bugungi 5 vazifa holati |
| GET | `/api/v1/coins` | foydalanuvchi | Balans va so‘nggi tranzaksiyalar (`label` — sababning o‘zbekcha nomi) |
| GET | `/api/v1/shop` | foydalanuvchi | Buyumlar: olingan / taqilgan |
| POST | `/api/v1/shop/{code}/buy`, `/equip` | foydalanuvchi | Xarid (409 — tanga yetmaydi), taqish/yechish |
| PATCH | `/api/v1/me/settings` | foydalanuvchi | Ism, eslatma vaqti (`HH:MM` / `off`), maxfiylik |
| GET | `/api/v1/leaderboards/{pages\|books\|active\|reviews}?period=` | foydalanuvchi | Top-10 va o‘z o‘rni (faqat rozilik berganlar) |
| GET | `/api/v1/readers/{id}` | foydalanuvchi | Ommaviy profil (yopiq — 404) |
| GET/POST/DELETE | `/api/v1/books/{id}/reviews` | foydalanuvchi | Sharhlar; yozish (422 — spam filtri/javonda yo‘q) |
| POST | `/api/v1/reviews/{id}/vote`, `/report` | foydalanuvchi | Foydali ovoz (toggle), shikoyat |
| GET | `/api/v1/quiz/{daily\|weekly}` | foydalanuvchi | Joriy savol yoki natija |
| POST | `/api/v1/quiz/{kind}/answer` | foydalanuvchi | `{index, option}` (409 — eskirgan javob) |
| GET | `/api/v1/clubs`, POST `/clubs/{id}/membership` | foydalanuvchi | Klublar, a’zolik |
| GET | `/api/v1/marathons`, POST `/marathons/{id}/join` | foydalanuvchi | Marafonlar va progress |
| GET | `/api/v1/me/referral` | foydalanuvchi | Taklif kodi, havola, statistika |
| POST | `/api/v1/recommendations` | foydalanuvchi | Javoblar (`want`, `category_id`, `topic`, `topic_text`, `length`, `mood`, `exclude_recent`) → 3–5 kitob + sabab; `source`: `ai` yoki `rules` |
| GET | `/api/v1/recommendations/{id}` | foydalanuvchi | Saqlangan tavsiya (faqat egasi, aks holda 404) |
| GET | `/api/v1/recommendations/daily` | foydalanuvchi | Kun kitobi (yoki `null`) |
| GET | `/api/v1/admin/stats` | admin+ | Platforma ko‘rsatkichlari (+ ochiq shikoyatlar) |
| GET | `/api/v1/admin/meta` | moderator+ | Formalar uchun ro‘yxatlar: tillar, manba turlari, viktorina mavzulari |
| GET/POST | `/api/v1/admin/books`, GET/PUT `/admin/books/{id}` | admin+ | Kitoblar (nashr qilinmaganlari ham): mualliflar, janrlar, teglar, qonuniy manbalar, muqova (https) |
| GET/POST | `/api/v1/admin/authors` | admin+ | Muallif qidirish va qo‘shish |
| GET/POST | `/api/v1/admin/categories`, PUT `/{id}` | admin+ | Janrlar (faollik, tartib) |
| GET | `/api/v1/admin/users`, `/admin/users/{id}` | admin+ | Qidiruv (ism, @username, Telegram ID), tafsilot, tranzaksiyalar, audit |
| POST | `/api/v1/admin/users/{id}/block`, `/unblock` | admin+ | Cheklash (sabab majburiy); o‘ziga va teng/yuqori rolga — 403 |
| PUT | `/api/v1/admin/users/{id}/role` | superadmin | `user`/`moderator`/`admin` (superadmin — faqat `ADMIN_IDS`) |
| POST | `/api/v1/admin/users/{id}/coins` | admin+ | Tanga tuzatish; `Idempotency-Key` sarlavhasi majburiy, izoh majburiy, ±10 000 |
| GET | `/api/v1/admin/reports`, POST `/admin/reports/{review_id}` | moderator+ | Shikoyatlar navbati; qaror `keep`/`hide`/`ban` |
| GET/POST | `/api/v1/admin/broadcasts`, POST `/{id}/cancel` | admin+ | Ommaviy xabar (oddiy matn, bir vaqtda bittasi — 409), progress, to‘xtatish |
| POST | `/api/v1/admin/clubs`, `/admin/marathons` | admin+ | Klub (faqat `https://t.me/`), marafon (mukofot 0–1000) |
| GET/POST | `/api/v1/admin/quiz`, PATCH `/{id}` | admin+ | Viktorina savollari (4 xil variant), faollik |
| GET | `/api/v1/admin/audit` | admin+ | Audit jurnali (kim, nima, qachon) |

Mini App: `GET /app/` — yig‘ilgan React ilovasi (`MINIAPP_DIR` berilganda), qat’iy CSP bilan.

Shartnoma: `miniapp/openapi.json` — Mini App TypeScript turlari shu fayldan yasaladi
(`make openapi`); backend testi uning joriy API bilan mosligini tekshiradi.

Chegaralar: foydalanuvchi bo‘yicha `API_RATE_LIMIT_REQUESTS` so‘rov / oyna (oshsa — `429` va `Retry-After`).

Xatolar: `401` — initData yo‘q, imzo noto‘g‘ri yoki muddati o‘tgan; `403` — hisob cheklangan
yoki rol yetarli emas.

## Rejalashtirilgan endpointlar

| Sprint | Endpointlar |
|---|---|
| 1→3 | `PATCH /me` (ism, qiziqishlar, janrlar, maxfiylik), `POST /me/onboarding`, `DELETE /me` |

Tamoyillar: kursor asosidagi sahifalash, Pydantic orqali kirish validatsiyasi, har bir yozish
amali uchun idempotentlik (`Idempotency-Key` sarlavhasi — tanga va xarid amallarida majburiy),
admin endpointlari `require_role(...)` bilan himoyalangan va audit jurnaliga yoziladi.
