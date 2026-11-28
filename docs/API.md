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
| PUT | `/api/v1/shelf/{book_id}` | foydalanuvchi | `status`, `is_favorite`, `rating` (1–5, tugatilganda), `note` |
| DELETE | `/api/v1/shelf/{book_id}` | foydalanuvchi | Javondan olib tashlash |
| POST | `/api/v1/reading-logs` | foydalanuvchi | `book_id?`, `pages` (≤1000), `minutes` (≤600) |
| GET | `/api/v1/stats?range=week\|month\|year\|all` | foydalanuvchi | Statistika, grafik qatori, seriya, maqsadlar progressi |
| GET/POST | `/api/v1/goals` | foydalanuvchi | Faol marralar progressi; yangi marra `{period, unit, target}` |
| DELETE | `/api/v1/goals/{id}` | foydalanuvchi | Marrani arxivlash |
| GET | `/api/v1/achievements` | foydalanuvchi | 10 ta yutuq: progress va ochilgan sana |
| GET | `/api/v1/tasks/today` | foydalanuvchi | Bugungi 5 vazifa holati |
| GET | `/api/v1/coins` | foydalanuvchi | Balans va so‘nggi tranzaksiyalar |
| GET | `/api/v1/shop` | foydalanuvchi | Buyumlar: olingan / taqilgan |
| POST | `/api/v1/shop/{code}/buy`, `/equip` | foydalanuvchi | Xarid (409 — tanga yetmaydi), taqish/yechish |
| PATCH | `/api/v1/me/settings` | foydalanuvchi | Ism, eslatma vaqti (`HH:MM` / `off`), maxfiylik |
| GET | `/api/v1/admin/stats` | admin+ | Platforma ko‘rsatkichlari |

Xatolar: `401` — initData yo‘q, imzo noto‘g‘ri yoki muddati o‘tgan; `403` — hisob cheklangan
yoki rol yetarli emas.

## Rejalashtirilgan endpointlar

| Sprint | Endpointlar |
|---|---|
| 1→3 | `PATCH /me` (ism, qiziqishlar, janrlar, maxfiylik), `POST /me/onboarding`, `DELETE /me` |
| 5 | `GET /leaderboards/{period}/{metric}`, `GET/POST /books/{id}/reviews`, `POST /reviews/{id}/vote`, `POST /reports`, `GET /quizzes/today`, `POST /quizzes/{id}/attempts`, `GET/POST /clubs`, `POST /clubs/{id}/join` |
| 6 | `POST /recommendations` (javoblar → 3–5 kitob + sabab) |
| 8 | `/admin/books` (CRUD + muqova yuklash), `/admin/categories`, `/admin/users` (cheklash, rol), `/admin/coins/adjust`, `/admin/achievements`, `/admin/quizzes`, `/admin/tasks`, `/admin/marathons`, `/admin/reports`, `/admin/broadcasts`, `/admin/audit` |

Tamoyillar: kursor asosidagi sahifalash, Pydantic orqali kirish validatsiyasi, har bir yozish
amali uchun idempotentlik (`Idempotency-Key` sarlavhasi — tanga va xarid amallarida majburiy),
admin endpointlari `require_role(...)` bilan himoyalangan va audit jurnaliga yoziladi.
