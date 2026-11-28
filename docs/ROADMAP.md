# Yo‘l xaritasi va sprint hisobotlari

## Har bir sprint uchun “Tayyor” mezoni (Definition of Done)

* Har bir tugma real backend va DB bilan ishlaydi; soxta yoki demo ma’lumot yo‘q.
* Yangi jadvallar — Alembic migratsiyasi bilan; model va sxema o‘rtasida farq yo‘q (test).
* Har bir foydalanuvchi oqimi e2e test bilan qoplangan (tugmalar matni bo‘yicha bosiladi).
* `ruff` va barcha testlar yashil; README va `docs/` yangilangan; alohida commit.
* Barcha matnlar o‘zbek tilida, tipografiya testi o‘tadi (‘ va ’ belgilar).

## Sprintlar

| # | Sprint | Asosiy natija | Holat |
|---|---|---|---|
| 1 | Ishlaydigan bot va ro‘yxatdan o‘tish | Onboarding (5 qadam), bosh menyu, profil, sozlamalar, tanga ledgeri + ro‘yxatdan o‘tish bonusi, RBAC, admin statistikasi, Mini App uchun xavfsiz API asosi | ✅ Tayyor |
| 2 | Kutubxona va qidiruv | Kitoblar, mualliflar, nashriyotlar, teglar; lotin/kirill qidiruvi (PostgreSQL FTS + trigram); saralashlar; kitob va muallif sahifalari; huquqiy manbalar modeli | ⏭ Keyingi |
| 3 | Javon va statistika | 5 bo‘limli shaxsiy javon, o‘qish jurnali (sahifa/daqiqa), sharh qoralamasi, haftalik/oylik/yillik statistika, profilda real ko‘rsatkichlar | |
| 4 | Marra, tangalar, yutuqlar | “Marralarim” (bir nechta parallel maqsad, progress paneli), davr yakunida mukofot, streak, 10 ta yutuq va badge, XP, kunlik vazifalar, kunlik ishlab topish chegarasi, tanga do‘koni | |
| 5 | Reyting, viktorina, hamjamiyat | Rozilik asosidagi reytinglar, sharhlar va ovozlar, viktorinalar, klublar, marafonlar, shikoyat va moderatsiya, referral tizimi | |
| 6 | AI tavsiyachi | Provider-agnostik adapter (API kalitlari faqat serverda), 5 savollik suhbat, 3–5 tavsiya + sabab; API bo‘lmasa qoidaviy tavsiyalar | |
| 7 | Premium Mini App | React + TS + Tailwind + Framer Motion, “Liquid Glass” dizayn tizimi, qorong‘i/yorug‘ rejim, Telegram tema ranglari bilan moslashuv; katalog, javon, profil, statistika grafiklari | |
| 8 | Admin panel va optimallashtirish | Mini App ichidagi himoyalangan admin: kitoblar CRUD, muqova yuklash, foydalanuvchilar, tangalar, yutuqlar, viktorinalar, marafonlar, shikoyatlar, xabar tarqatish; Sentry; kesh | |
| 9 | Testlar, deploy, production | Webhook rejimi, zaxira nusxa va tiklash, yuklama testi, monitoring, deploy qo‘llanmasi | |

---

## Sprint 1 hisoboti — 2026-yil 28-noyabr

### Bajarildi

**Telegram bot**
* `/start` → premium welcome → qisqa tanishtiruv → 5 qadamli onboarding:
  1. ism (Telegram’dagi ismni qoldirish yoki yangisini yozish, validatsiya bilan);
  2. qiziqishlar (6 ta, bir nechtasini tanlash);
  3. sevimli janrlar (11 ta janrdan 1–5 tasi);
  4. kitobxonlik maqsadi (5 ta shablon, shaxsiy maqsad: davr → birlik → son, yoki keyinroq);
  5. profil maxfiyligi (ommaviy / yopiq — reytingda ishtirok roziligi).
* Har bir qadamda progress indikatori (`●●●○○ · 3/5`) va “← Orqaga”.
* Yakunda barcha javoblar **bitta atomar tranzaksiyada** saqlanadi, +50 🪙 bonus va 🎉 effektli tabrik.
* Bosh menyu: 10 bo‘lim, salomlashish Toshkent vaqtiga qarab, tangalar, daraja va maqsad.
* **Ishlaydigan bo‘limlar:** 👤 Mening profilim, 🪙 Kitob tangalari (balans, tarix, qoidalar),
  ⚙️ Sozlamalar (ism, qiziqishlar, janrlar, maqsad, profil ommaviyligi, reytingda ishtirok,
  hisobni o‘chirish).
* **Keyingi sprintlardagi bo‘limlar** (Kutubxona, Qidiruv, Tavsiya, Marralar, Yutuqlar,
  Statistika, Kitobxonlar) — halol “tayyorlanmoqda” ekrani: nima kelishini ko‘rsatadi va bosh
  menyuga qaytaradi. Soxta ma’lumot ko‘rsatilmaydi. Bo‘lim tayyor bo‘lgach `UPCOMING_SECTIONS`dan
  olib tashlanadi.
* `/menu`, `/profile`, `/settings`, `/help`, `/cancel`; buyruqlar menyusi va bot tavsifi o‘zbek tilida.
* `/admin` — faqat admin rollari uchun statistika (ruxsatsiz foydalanuvchiga panel mavjudligi bilinmaydi).

**Backend va xavfsizlik**
* PostgreSQL sxemasi (7 jadval), Alembic migratsiyasi + 11 ta janr seed’i.
* Kitob tangalari ledgeri: idempotentlik kaliti, qator qulfi, manfiy balansga qarshi CHECK, admin tuzatishi audit bilan.
* RBAC (`ADMIN_IDS` orqali superadmin bootstrap + audit), bloklangan foydalanuvchilarni to‘xtatish.
* Rate limiting (Redis / xotira), faqat shaxsiy chatlar, HTML escape, global xatolar handleri.
* Hisobni o‘chirish (cascade) + HMAC tombstone (bonusni qayta olishga qarshi).
* FastAPI: `/health`, `/health/ready`, `/api/v1/me`, `/api/v1/categories`, `/api/v1/admin/stats`;
  Telegram initData kriptografik tekshiruvi.

**Sifat**
* 92 ta test: domen qoidalari, matnlar tipografiyasi, initData, servislar (haqiqiy PostgreSQL,
  shu jumladan 5 ta parallel so‘rovda mukofot bir marta berilishi), botning to‘liq e2e oqimlari
  (har bir bosh menyu tugmasi), API va RBAC.
* `ruff` lint/format, GitHub Actions CI (PostgreSQL + Redis servislari).
* Docker Compose: postgres, redis, migrate, bot, api.

### Testlar topgan va tuzatilgan xatolar
* **Onboarding holati yo‘qolishi:** tanga ledgeridagi `populate_existing` bilan qulflash flush
  qilinmagan `onboarded_at`ni bazadagi eski qiymat bilan almashtirib yuborardi. Tuzatildi
  (qulfdan oldin flush), uchala shunday joyda himoya qo‘shildi.
* Raqam kiritishda arab-hind raqamlari (`٣`) qabul qilinardi — endi faqat ASCII raqamlar.

### Cheklovlar va ochiq savollar
* Bu muhitda Docker daemon va `api.telegram.org`ga tarmoq yo‘q edi: Docker image yig‘ilishi va
  haqiqiy Telegram bilan ulanish sinovdan o‘tmagan (compose konfiguratsiyasi tekshirildi; bot
  ishga tushish zanjiri `getMe`gacha ishlashi tasdiqlandi). Haqiqiy token bilan birinchi ishga
  tushirishda tekshirish kerak.
* 🎉 xabar effekti Telegram tomonidan qo‘llab-quvvatlanmasa, xabar effektsiz yuboriladi.
* Daraja (XP) tizimi tayyor, lekin XP manbalari Sprint 4’da qo‘shiladi — hozir hamma 1-darajada.
