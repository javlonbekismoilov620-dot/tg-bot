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
| 2 | Kutubxona va qidiruv | Kitoblar, mualliflar, nashriyotlar, teglar; lotin/kirill qidiruvi (pg_trgm); saralashlar; kitob va muallif sahifalari; huquqiy manbalar modeli; boshlang‘ich katalog | ✅ Tayyor |
| 3 | Javon va statistika | 5 bo‘limli shaxsiy javon, o‘qish jurnali (sahifa/daqiqa), tugatilgan kitobni baholash (1–5), “Ko‘p o‘qilganlar” va “Eng yuqori baholanganlar” saralashlari, haftalik/oylik/yillik statistika, profilda real ko‘rsatkichlar | ✅ Tayyor |
| 4 | Marra, tangalar, yutuqlar | “Marralarim” (bir nechta parallel maqsad, progress paneli), davr yakunida mukofot, streak, 10 ta yutuq va badge, XP, kunlik vazifalar, kunlik ishlab topish chegarasi, tanga do‘koni | ✅ Tayyor |
| 5 | Reyting, viktorina, hamjamiyat | Rozilik asosidagi reytinglar, sharhlar va ovozlar, viktorinalar, klublar, marafonlar, shikoyat va moderatsiya, referral tizimi | ✅ Tayyor |
| 6 | AI tavsiyachi | Provider-agnostik adapter (API kalitlari faqat serverda), 5 savollik suhbat, 3–5 tavsiya + sabab; API bo‘lmasa qoidaviy tavsiyalar | ✅ Tayyor |
| 7 | Premium Mini App | React + TS + Tailwind + Framer Motion, “Liquid Glass” dizayn tizimi, qorong‘i/yorug‘ rejim, Telegram tema ranglari bilan moslashuv; katalog, javon, profil, statistika grafiklari | ✅ Tayyor |
| 8 | Admin panel va optimallashtirish | Mini App ichidagi himoyalangan admin: kitoblar CRUD, muqova, foydalanuvchilar, tangalar, viktorinalar, klub va marafonlar, shikoyatlar, ommaviy xabarlar, audit; API rate limit; Sentry | ✅ Tayyor |
| 9 | Testlar, deploy, production | Webhook rejimi, zaxira nusxa va tiklash, yuklama testi, monitoring, deploy qo‘llanmasi | ✅ Tayyor |

---

## Sprint 9 hisoboti — 2026-yil 28-noyabr

### Bajarildi
* **Webhook rejimi** (`BOT_MODE=webhook`): bot o‘z aiohttp serverida (`:8080`) yangilanishlarni
  qabul qiladi, Telegram’ning `X-Telegram-Bot-Api-Secret-Token` sarlavhasi tekshiriladi (noto‘g‘ri yoki
  yo‘q — 401), `/telegram/health` sog‘liq tekshiruvi, `docker stop`da toza to‘xtash (SIGTERM),
  qayta ishga tushishda yangilanishlar yo‘qolmaydi. Sozlamalar ishga tushishdan oldin tekshiriladi
  (https manzil, 16+ belgili maxfiy token).
* **`docker-compose.prod.yml`:** Caddy (avtomatik HTTPS, HSTS, gzip/zstd, JSON loglar),
  `/telegram/*` → bot, qolgani → API va Mini App; PostgreSQL tashqariga yopiq; bot va API uchun
  healthcheck; `API_WORKERS`; production loglari JSON.
* **Zaxira nusxalar:** `backup` xizmati har 24 soatda `pg_dump` (avval vaqtinchalik faylga, keyin
  o‘qilishi tekshiriladi), `BACKUP_RETENTION_DAYS`; `restore.sh` — `CONFIRM=yes`siz ishlamaydi,
  bitta tranzaksiyada tiklaydi; `make backup` / `make restore`.
* **Tiklash mashqi o‘tkazildi:** nusxa yangi bazaga tiklandi — foydalanuvchilar, kitoblar, o‘qish
  qaydlari, tranzaksiyalar va migratsiya versiyasi aynan mos; mavjud baza ustiga qayta tiklash ham
  ishladi.
* **Yuklama testi** (`deploy/loadtest.py`, `make loadtest`): bitta API jarayoni, 20 parallel mijoz,
  15 soniya — 3 058 so‘rov, ~203 so‘rov/s, p50 101 ms, p95 142 ms, p99 191 ms, xato yo‘q.
* **`docs/DEPLOY.md`:** talablar, Telegram sozlamalari, `.env`, ishga tushirish, har deploy’dan keyingi
  tekshiruv ro‘yxati, yangilash va orqaga qaytarish, zaxira nusxa/tiklash, monitoring, xavfsizlik
  ro‘yxati.
* 285 ta test (+8): webhook maxfiy tokeni (haqiqiy `/start` webhook orqali qayta ishlanadi), sog‘liq
  tekshiruvi, webhook sozlamalari validatsiyasi.

### Cheklovlar
* Docker image va Caddy bu muhitda ishga tushirib ko‘rilmadi (Docker daemon yo‘q); compose
  konfiguratsiyasi `docker compose config` bilan tekshirildi, har bir qism (bot webhook, API,
  Mini App, zaxira/tiklash skriptlari) alohida sinaldi.

---

## Sprint 8 hisoboti — 2026-yil 28-noyabr

### Bajarildi
* **🛡 Admin panel (Mini App → Profil → «Admin panel»)** — alohida yuklanadigan bo‘lak (11 KB gzip):
  oddiy kitobxonlar bu kodni umuman yuklab olmaydi. Himoya serverda (RBAC), interfeysdagi
  yashirish — faqat qulaylik.
  * **Boshqaruv paneli:** foydalanuvchilar, faollik, kitoblar, berilgan tangalar, ochiq shikoyatlar,
    qidiruv va natijasiz qidiruvlar.
  * **Kitoblar:** qidiruv (nashr qilinmaganlari ham), yaratish va tahrirlash — mualliflar (qidirish
    yoki yangisini qo‘shish), 1–5 janr, teglar, til, yil, sahifalar, ISBN (nazorat raqami), muqova
    (faqat https, oldindan ko‘rish), nashr holati, qonuniy manbalar (fayl uchun litsenziya izohi
    majburiy).
  * **Janrlar:** nom, emoji, faollik.
  * **Foydalanuvchilar:** ism, @username yoki Telegram ID bo‘yicha qidiruv; tafsilot (tangalar,
    o‘qilgan kitoblar, tranzaksiyalar, admin amallari tarixi); cheklash (sabab majburiy) va
    cheklovni olish; rollar (faqat superadmin, superadmin roli faqat `ADMIN_IDS` orqali);
    tanga tuzatish — izoh majburiy, ±10 000, `Idempotency-Key` bilan ikki marta bosish xavfsiz.
  * **Shikoyatlar (moderator+):** navbat, qoldirish / yashirish / yashirish va bloklash.
  * **📣 Ommaviy xabar:** oddiy matn (HTML talqin qilinmaydi), qabul qiluvchilar soni, tasdiqlash,
    progress (har 4 soniyada yangilanadi), to‘xtatish. Bot jarayoni 25 tadan, ~20 xabar/soniya
    tezlikda yuboradi; to‘xtab qolsa `cursor_user_id`dan davom etadi; botni bloklaganlar
    belgilanadi; bir vaqtda faqat bitta xabar.
  * **Hamjamiyat:** klub (faqat `https://t.me/` havola), marafon (sanalar tartibi, mukofot
    0–1000), viktorina savoli (4 ta har xil variant) va savollarni yoqish/o‘chirish.
  * **Audit jurnali:** kim, nima, qachon — barcha admin amallari.
* **Xavfsizlik:** API’da foydalanuvchi bo‘yicha so‘rovlar chegarasi (Redis yoki xotira, `429` +
  `Retry-After`); ixtiyoriy Sentry (`SENTRY_DSN`) — sarlavhalar (initData), cookie, so‘rov tanasi va
  foydalanuvchi ma’lumoti yuborilmaydi.
* **Optimallashtirish:** admin kodi alohida bo‘lakda; faol ommaviy xabarlar uchun qisman indeks.
* Migratsiya `0007`, 277 ta test (+14): RBAC, rollar ierarxiyasi, katalog validatsiyasi (http
  muqova, ISBN, til, litsenziyasiz fayl, takroriy ISBN), cheklash, idempotent tangalar,
  moderatsiya, ommaviy xabar yuborish (jumladan botni bloklagan foydalanuvchi), to‘xtatish,
  viktorina/klub/marafon validatsiyasi, rate limit, Sentry tozalagichi.

### Testlar topgan va tuzatilgan xatolar
* Audit jurnalida ismini kiritmagan admin “noma’lum” ko‘rinardi — Telegram ismi ishlatiladi.
* Admin testlari sessiya bo‘yi yuklanadigan katalogni o‘zgartirib, boshqa testlarga ta’sir qilardi —
  har testdan keyin yangi yozuvlar tozalanadi.

### Cheklovlar
* Muqova hozircha havola orqali (fayl yuklash uchun obyekt saqlash xizmati kerak).
* Bir asarning turli nashrlari (til, nashriyot, ISBN) alohida jadvalda emas — keyingi bosqich.

---

## Sprint 7 hisoboti — 2026-yil 28-noyabr

### Bajarildi
* **`miniapp/`** — React 19 + TypeScript (strict) + Tailwind 4 + Framer Motion + TanStack Query,
  Vite bilan yig‘iladi (JS 142 KB gzip).
* **“Liquid Glass” dizayn tizimi:** shaffof “shisha” kartalar (`backdrop-filter`), fondagi yumshoq
  rangli dog‘lar, suzuvchi pastki tab-bar, bahor (spring) animatsiyalari, haptika. Ranglar
  Telegram tema parametrlaridan olinadi — foydalanuvchining yorug‘/qorong‘i va istalgan rangli
  mavzusiga avtomatik moslashadi; xavfsiz hududlar (notch, home indicator) hisobga olinadi;
  `prefers-reduced-motion` hurmat qilinadi.
* **Sahifalar (12):** bosh sahifa (daraja va XP, tangalar, seriya, asosiy marra halqasi, o‘qilayotgan
  kitoblar va tezkor qayd, kun kitobi, kunlik vazifalar), kutubxona (lotin/kirill qidiruv, janrlar,
  to‘plamlar, sahifalash), kitob (javon holati, sevimli, baho, o‘qish qaydi, qonuniy manbalar,
  sharhlar), muallif, javon (5 bo‘lim), statistika (hafta/oy/yil grafigi, seriya, janr, marralar),
  marralar (yaratish va o‘chirish), yutuqlar, reyting, profil (maxfiylik va eslatma sozlamalari),
  tangalar tarixi, AI tavsiya (5 savol).
* **Telegram integratsiyasi:** `initData` har so‘rovda serverda tekshiriladi; tizim “Orqaga”
  tugmasi ichki sahifalarda; chuqur havolalar (`startapp=book_12`, `recommend`, `stats`);
  ro‘yxatdan o‘tmagan yoki Telegram’dan tashqarida ochilgan holatlar uchun halol ekranlar.
* **Grafik:** bitta rangli ustunlar, 4px yumaloq uchlar, sokin to‘r; ustunni bosganda kun va qiymat
  sarlavhada ko‘rsatiladi; ekran o‘quvchilari uchun yashirin jadval.
* **Backend:** API Mini App’ni `/app/` ostida beradi (qat’iy CSP, hash’langan fayllar uchun uzoq
  kesh); bot menyu tugmasi va «📱 Ilovani ochish» (`MINIAPP_URL`); javon amali `notices`
  qaytaradi; tanga tarixida `label`, kitobda `language_name`; `export-openapi` buyrug‘i.
* **Shartnoma testi:** `miniapp/openapi.json` joriy API bilan mos kelishi va TypeScript turlarida
  barcha sxemalar borligi tekshiriladi; Mini App matnlari o‘zbek tipografiyasi va frontendda
  maxfiy kalit yo‘qligi testlanadi.
* **Deploy:** Docker multi-stage (Node → Mini App, Python → bot/API), `.dockerignore`, CI’da Mini App
  tip tekshiruvi va build.
* Haqiqiy API va to‘ldirilgan DB bilan Playwright orqali to‘liq o‘tish: konsol xatosi va
  muvaffaqiyatsiz so‘rov yo‘q. 263 ta backend testi (+10).

### Testlar va ko‘rib chiqish topgan xatolar
* Kutubxona standart holatda «Ommabop» to‘plamini ochardi — yangi katalogda u bo‘sh (to‘plam faqat
  haqiqiy ko‘rishlardan). Endi standart — «Yangi», bo‘sh to‘plamlarda sababi tushuntiriladi.
* Grafik tooltip’i ekran chetidan chiqib ketardi — qiymat sarlavhaga ko‘chirildi; o‘q shkalasi
  aniqroq (masalan, 54 → 60, avval 100 edi).
* Kichik muqovalarda nomlar so‘z o‘rtasidan bo‘linardi — kichik muqovada nomning bosh harfi.
* `.env`dagi bo‘sh `MINIAPP_DIR=` Docker image’dagi qiymatni bekor qilib, ilova berilmay qolardi —
  compose’da aniq qiymat, `.env.example`da izoh.
* Sprint 5 migratsiyasi formatlanmagan holda commit qilingan edi (CI lint) — tuzatildi.

### Cheklovlar
* Sharh yozish va viktorina hozircha botda (API tayyor, Mini App ekranlari keyingi bosqichda).
* Docker image bu muhitda yig‘ib ko‘rilmadi (Docker daemon yo‘q); compose konfiguratsiyasi
  tekshirildi, Mini App va backend alohida yig‘ilib sinaldi.

---

## Sprint 6 hisoboti — 2026-yil 28-noyabr

### Bajarildi
* **🧠 «Menga kitob tavsiya qil»:** 5 ta savol — nima o‘qish (badiiy / bilim / o‘zini
  rivojlantirish), janr (⭐ sevimlilar belgilangan), mavzu (tayyor variantlar yoki
  «✍️ O‘zim yozaman»), hajm, kayfiyat. Har savolda «🤷 Farqi yo‘q» va «← Orqaga».
  Javoblar callback ichida saqlanadi — bot qayta ishga tushsa ham tugmalar ishlaydi.
* **Natija:** 3–5 ta kitob, har biri uchun sabab; kitob kartochkasidan «Orqaga» tavsiyalarga
  qaytaradi. «🔄 Boshqa variantlar» — yaqinda (6 soat) xuddi shu javoblar bilan berilgan
  kitoblar takrorlanmaydi. «🕘 Oxirgi tavsiyalar» va «🧠 Qaytadan tanlash».
* **Provayder almashtiriladigan arxitektura** (`services/recommender/`):
  * `Recommender` protokoli; `ClaudeRecommender` (Anthropic SDK, strukturali chiqish —
    Pydantic sxema) va `RuleBasedRecommender`.
  * API kaliti faqat server muhitida (`ANTHROPIC_API_KEY`), frontendga hech qachon chiqmaydi.
  * AI’ga faqat oldindan saralangan 25 ta katalog nomzodi yuboriladi; javobdagi har bir ID
    nomzodlar ro‘yxati bilan tekshiriladi — AI katalogda yo‘q kitobni «o‘ylab topa olmaydi».
  * AI rad etsa, vaqti o‘tsa, limitga tushsa yoki noto‘g‘ri javob bersa — avtomatik ravishda
    qoidaviy tavsiyaga o‘tiladi, sababi jurnalga yoziladi (`fallback_reason`), foydalanuvchiga
    halol izoh ko‘rsatiladi. AI 3 tadan kam tanlasa — qoidaviy natijalar bilan to‘ldiriladi.
  * Xarajat nazorati: bir foydalanuvchiga kuniga `AI_DAILY_LIMIT` ta AI urinishi (standart 10;
    muvaffaqiyatsiz urinishlar ham hisoblanadi).
  * AI javobini kutish paytida DB ulanishi bo‘shatiladi (ulanishlar pulini band qilmaslik).
* **Qoidaviy tavsiyachi** (API kalitisiz ham to‘liq ishlaydi): janr, istak, mavzu, kayfiyat,
  hajm, sevimli janrlar, qiziqishlar va kitobxonlar baholari bo‘yicha ball. Sabablar faqat
  haqiqiy moslik signallaridan yig‘iladi; bir muallifdan bitta kitob.
* **📖 Kun kitobi:** profilga eng mos 5 ta kitobdan sana bo‘yicha bittasi (kun davomida
  o‘zgarmaydi, javondagilar chiqarib tashlanadi).
* **Rag‘bat:** tavsiya qilingan kitobni 90 kun ichida tasdiqlangan holda o‘qib tugatish —
  +10 🪙 va +20 XP (bir kitobga bir marta).
* **Jurnal:** `recommendation_requests` (javoblar, provayder, model, kechikish, zaxira sababi)
  va `recommendation_items` (tartib, kitob, sabab).
* **API:** `POST /api/v1/recommendations`, `GET /api/v1/recommendations/{id}` (faqat egasi),
  `GET /api/v1/recommendations/daily`.
* Migratsiya `0006`, 253 ta test (+32). Testlarda haqiqiy API chaqirilmaydi — soxta provayder
  va soxta Anthropic mijozi ishlatiladi.

### Testlar topgan va tuzatilgan xatolar
* Kalit so‘zlar qism-satr sifatida qidirilgani uchun yolg‘on sabablar chiqardi: «ona» —
  «zamonaviy» ichida, «boy» — «bo‘yicha» ichida. Endi moslik so‘z boshidan, qisqa kalit so‘zlar
  esa faqat butun so‘z sifatida tekshiriladi.
* Sabab «…» qo‘shtirnog‘i bilan boshlansa, birinchi harf kichik qolardi — tuzatildi.

### Cheklovlar
* Katalogdagi kitoblarning sahifa soni hali kiritilmagan, shuning uchun «hajm» savoli faqat
  sahifa soni ma’lum kitoblarga ta’sir qiladi (noma’lum hajm jarimaga sabab bo‘lmaydi).
  Nashrlar ma’lumoti admin panelda to‘ldiriladi (Sprint 8).

---

## Sprint 5 hisoboti — 2026-yil 28-noyabr

### Bajarildi
* **👥 Kitobxonlar bo‘limi:** reytinglar, viktorina, klublar, marafonlar, do‘stni taklif qilish.
* **🏆 Reytinglar:** sahifalar, kitoblar, faollik (o‘qilgan kunlar), foydali sharhlar ovozlari —
  hafta, oy va yil kesimida. Faqat ommaviy profilli va reytingga rozilik bergan kitobxonlar
  ko‘rinadi. Kitobxon o‘z o‘rnini ko‘radi, ommaviy profillarni ochish mumkin.
  Firibgarlikka qarshi: kuniga ko‘pi bilan 1000 sahifa hisoblanadi, kitoblar faqat
  tasdiqlangan tugatishlar.
* **💬 Ommaviy sharhlar:** kitob kartochkasida «💬 Sharhlar (N)».
  * Sharhni faqat javondagi kitobga yozish mumkin; bitta kitobga bitta sharh, tahrirlash va
    o‘chirish mumkin.
  * Spam filtri: havola, @username, faqat bosh harflar, takroriy belgilar; minimal uzunlik;
    kuniga 5 ta sharh.
  * 👍 Foydali ovoz — 3 ta ovozdan keyin muallifga bir marta +15 🪙. O‘z sharhiga ovoz berib
    bo‘lmaydi.
* **⚠️ Shikoyat va 🛡 moderatsiya:**
  * Shikoyat sababi tanlanadi, takroriy shikoyat hisoblanmaydi.
  * 3 ta shikoyatdan keyin sharh avtomatik yashiriladi.
  * `/moderation` (moderator+) buyrug‘i bilan qaror qabul qilinadi: qoldirish, yashirish yoki
    yashirish va bloklash. Har bir qaror audit jurnaliga yoziladi.
* **🧩 Viktorinalar:**
  * Kunlik viktorina 5 savoldan, haftalik 10 savoldan iborat; shu kuni yoki haftada hamma bir xil
    savollarni oladi.
  * Har bir viktorinani bir marta ishlash mumkin; holat bazada saqlanadi, eski tugma bosilsa
    himoya ishlaydi.
  * Har javobdan keyin izoh ko‘rsatiladi. 3 va undan ko‘p to‘g‘ri javob uchun +10 🪙, kunlik
    vazifa ham hisoblanadi.
  * 35 ta tekshirilgan savol: mualliflar, adabiyot tarixi, asarlar mazmuni (`import-quiz`).
* **👥 Klublar:** a’zo bo‘lish yoki chiqish, klubning Telegram guruhiga havola, hozir
  o‘qilayotgan kitob.
* **🏃 Marafonlar:**
  * Muddatli marafon: sahifa yoki kitob marrasi, shaxsiy progress va yetakchilar.
  * Marra bajarilganda bir marta mukofot beriladi; tugagan marafonga qo‘shilib bo‘lmaydi.
* **🤝 Referral:** shaxsiy havola (`t.me/<bot>?start=ref_KOD`) va ulashish tugmasi.
  Taklif qilgan kitobxon mukofotni do‘sti **birinchi marta o‘qishni qayd etganda** oladi
  (ro‘yxatdan o‘tishning o‘zi yetmaydi), oyiga ko‘pi bilan 10 ta; o‘zini-o‘zi taklif qilib
  bo‘lmaydi.
* **API:** `/leaderboards/{metric}`, `/readers/{id}`, `/books/{id}/reviews`, `/reviews/{id}/vote|report`,
  `/quiz/{kind}` + `/answer`, `/clubs`, `/marathons`, `/me/referral`.
* Migratsiya `0005`, 221 ta test (+20).

### Ochiq masala
* Klub va marafonlarni yaratish — admin panelda (Sprint 8); hozircha bo‘limlar halol bo‘sh holatni
  ko‘rsatadi.

---

## Sprint 4 hisoboti — 2026-yil 28-noyabr

### Bajarildi
* **🎯 Marralarim:** bir vaqtda 5 tagacha parallel marra (kunlik, haftalik, oylik, yillik; kitob yoki
  sahifa), har biri progress paneli bilan; qo‘shish (tayyor shablonlar yoki shaxsiy), o‘chirish
  (tarix saqlanadi), bajarilgan marralar soni. Sozlamalardagi «🎯 Marralar» shu bo‘limga olib boradi.
* **Mukofot dvigateli** (`services/rewards.py`): har bir harakatdan keyin tanga, XP, marra, kunlik
  vazifa, yutuq va yangi daraja — bitta tranzaksiyada, idempotent kalitlar bilan. Natija foydalanuvchiga
  qisqa xabarlar sifatida ko‘rsatiladi («🎉 Kitob tugatildi: +30 🪙 · +50 XP»).
* **Tanga iqtisodiyoti faol:** kitob tugatish 30, kunlik/haftalik/oylik/yillik marra 5/20/50/200,
  kunlik vazifalar 2–5 (+10 bonus), yutuqlar 20–250. Kunlik faollik chegarasi — 150 🪙.
* **Firibgarlikka qarshi:**
  * mukofot va marraga faqat **o‘qish dalili** bor kitoblar kiradi — shu kitob bo‘yicha qayd yoki
    kamida 1 kun «o‘qiyapman» holati;
  * bir davrda marra mukofoti bir marta beriladi (marrani o‘chirib qayta qo‘yish yordam bermaydi);
  * kichik marralar («Yiliga 1 kitob») nishonlanadi, lekin tanga bermaydi;
  * sahifa XP’si kuniga 300 bilan cheklangan.
* **🏆 10 ta yutuq** (bronza / kumush / oltin / olmos) — ochilganlari sanasi bilan, yopiqlari
  progress paneli bilan.
* **📅 5 ta kunlik vazifa:** 20 sahifa, fikr yozish, yangi kitob bilan tanishish, viktorina,
  maqsadni tekshirish. Bajarilishi hodisalardan avtomatik aniqlanadi.
* **🛍 Tanga do‘koni:** 3 ta ramka va 3 ta nishon (kosmetik). Xarid SAVEPOINT ichida — tanga yetmasa
  izsiz bekor bo‘ladi. Taqish/yechish; bezak profilda ko‘rinadi.
* **🔔 O‘qish eslatmalari:** sozlamalarda vaqt tanlanadi. Fon jarayoni har daqiqada ishlaydi,
  10 daqiqalik oyna bilan. Bugun o‘qigan foydalanuvchiga eslatma bormaydi, botni bloklaganlarda
  avtomatik o‘chadi. Bot bir necha nusxada ishlasa ham eslatma ikki marta ketmaydi
  (`UPDATE … RETURNING`).
* Bosh menyu va profilda vazifalar va yutuqlar soni.
* **API:** `/goals` (GET/POST/DELETE), `/achievements`, `/tasks/today`, `/coins`, `/shop`,
  `/shop/{code}/buy|equip`, `PATCH /me/settings`.
* Migratsiya `0004`, 201 ta test (+16).

---

## Sprint 3 hisoboti — 2026-yil 28-noyabr

### Bajarildi
* **Shaxsiy javon** (5 bo‘lim): 📖 Hozir o‘qiyapman, 📌 O‘qimoqchiman, ✅ Tugatdim, ⏳ Keyinroq o‘qiyman,
  ❤️ Sevimlilarim. Kutubxona bosh sahifasi va statistikadan kirish; bo‘lim sahifalari sahifalash bilan.
* **Kitob kartochkasida javon amallari:** javonga qo‘shish/holatni o‘zgartirish, sevimli,
  o‘qishni qayd etish, shaxsiy qayd (faqat egasiga ko‘rinadi), 1–5 yulduzli baho (faqat tugatilgan
  kitobga), tasdiq bilan olib tashlash. Kartochkada: o‘rtacha baho, o‘qiganlar va hozir o‘qiyotganlar.
* **O‘qish qaydi:** kitob → sahifalar (tugma yoki matn, 1–1000) → vaqt (tugmalar yoki o‘tkazib yuborish).
  Katalogda yo‘q kitob uchun ham («Boshqa kitob»). Qayd kitobni avtomatik «o‘qiyapman»ga o‘tkazadi.
* **📊 Statistikam:** hafta / oy / yil / umumiy — sahifalar, vaqt, tugatilgan kitoblar, o‘qilgan kunlar,
  uzluksiz o‘qish (joriy va eng yaxshi), eng ko‘p o‘qilgan janr, Unicode grafiklar (kunlar,
  haftalar, oylar), barcha faol maqsadlar progressi. Bo‘sh holatda yo‘l-yo‘riq.
* **Profil va bosh menyu** endi real ko‘rsatkichlar: o‘qilgan kitoblar, sahifalar, uzluksiz o‘qish,
  maqsad progressi («Yiliga 12 ta kitob — 4/12»).
* **Yangi saralashlar:** ✅ Ko‘p o‘qilganlar, ⭐ Eng yuqori baholanganlar — faqat javon ma’lumotidan.
* **Kunlik maqsad** («Kuniga 30 sahifa»); kunlik maqsad faqat sahifalarda.
* **Domen hodisalari** (kitob tugatildi, o‘qish qayd etildi, qayd yozildi) — Sprint 4 gamifikatsiyasi
  shu hodisalarga ulanadi.
* **API:** `GET /shelf`, `PUT/DELETE /shelf/{book_id}`, `POST /reading-logs`, `GET /stats`;
  kitob sahifasida baholar va foydalanuvchining javon holati.
* Migratsiya `0003`: `shelf_entries`, `reading_logs` (DB darajasida chegaralar: sahifa ≤ 1000,
  vaqt ≤ 600 daqiqa, baho 1–5, bitta kitob — bitta yozuv).
* 185 ta test (+19).

### Testlar topgan va tuzatilgan xatolar
* Kitob javonga to‘g‘ridan-to‘g‘ri «✅ Tugatdim» holatida qo‘shilganda tugatilgan sana va
  «kitob tugatildi» hodisasi yo‘qolardi — statistika, maqsad va mukofotlar uni ko‘rmasdi.
* `profile()` ichida o‘zgaruvchi nomi to‘qnashuvi (daraja progressi maqsad progressini yashirardi).

---

## Sprint 2 hisoboti — 2026-yil 28-noyabr

### Bajarildi

**Kutubxona (bot)**
* 📚 Kutubxona bosh sahifasi: kitoblar va mualliflar soni, to‘plamlar, janrlar
  (foydalanuvchining sevimli janrlari ⭐ bilan birinchi o‘rinda, bo‘sh janrlar ko‘rsatilmaydi).
* Janr sahifalari — alifbo bo‘yicha, sahifalash bilan (◀️ ▶️).
* To‘plamlar: 🆕 Yangi qo‘shilganlar, 🔥 Eng mashhurlari, 📈 Trenddagi. Mashhurlik va trend —
  **real ko‘rishlar** asosida (kitob sahifasini ochgan noyob kitobxonlar, trend — so‘nggi 7 kun).
  Ma’lumot bo‘lmasa, halol bo‘sh holat ko‘rsatiladi — sun’iy “mashhur” ro‘yxat yo‘q.
* ✍️ Mualliflar ro‘yxati va muallif sahifasi (hayot yillari, qisqa ma’lumot, asarlari).
* Kitob kartochkasi: muqova (bo‘lsa — xabar ustida katta rasm), asl nomi, muallif(lar),
  yig‘iladigan tavsif, janr, nashr yili, asl tili, sahifalar, nashriyot, ISBN, teglar,
  qiziqqan kitobxonlar soni, qonuniy o‘qish/xarid tugmalari.
* “← Orqaga” kitob ochilgan joyga (janr sahifasi, to‘plam, qidiruv natijasi, muallif) aniq qaytaradi.

**Qidiruv**
* Nom, muallif, asl nom, janr va teglar bo‘yicha. Lotin va kirill, apostrofli/apostrofsiz
  (`O‘tkan` = `O'tkan` = `Otkan` = `Ўткан`), turkcha harflar, xatolarga chidamli
  (`xoshimov` → Hoshimov, `dostoevskiy` → Dostoyevskiy) — PostgreSQL `pg_trgm` + GIN indeks.
* Muallif mos kelsa, natijalar tepasida muallif sahifasiga tugma.
* Ro‘yxatdan o‘tgan foydalanuvchi istalgan matnni yozsa — bu qidiruv (alohida tugma shart emas).
* Qidiruvlar jurnali: natijalar sahifalari o‘chmaydi, foydalanuvchi faqat o‘z qidiruvini ocha oladi;
  `/admin`da “Ko‘p izlangan, lekin topilmagan” ro‘yxati — katalogni to‘ldirish uchun.

**Katalog va mualliflik huquqi**
* 10 ta yangi jadval (migratsiya `0002`), manbalar uchun DB darajasida qoidalar: faqat `https`,
  fayl manbasi litsenziya izohisiz saqlanmaydi.
* `python -m marifa.cli import-catalog` — tekshiruvli, tranzaksion, idempotent import
  (standart: faqat yangi yozuvlar). Docker’da `migrate` bosqichida avtomatik.
* Boshlang‘ich katalog: 42 muallif, 49 kitob. Nashrga bog‘liq ma’lumotlar (ISBN, sahifalar,
  nashriyot, muqova) va havolalar ataylab qo‘shilmagan — ularni taxmin qilib bo‘lmaydi
  ([docs/CATALOG.md](CATALOG.md)).

**API:** `GET /api/v1/books` (qidiruv, janr, saralash, sahifalash), `/books/{id}` (avtorizatsiya
bo‘lsa ko‘rish qayd etiladi), `/authors`, `/authors/{id}`, `/categories` (kitoblar soni bilan).

**Sifat:** 166 ta test (+74): normallashtirish, ISBN, qidiruv sifati (kirill, xato, asl nom),
real ko‘rishlar asosidagi saralash, import va huquqiy cheklovlar, bot e2e navigatsiyasi, API.

### Testlar topgan va tuzatilgan xatolar
* Janr sahifasi ko‘rishlar bo‘yicha saralangani uchun kitob ochilgach tartib o‘zgarib, “Orqaga”
  boshqa sahifani ko‘rsatardi → janr sahifalari barqaror alifbo tartibida.
* 2 harfli so‘rovlar so‘z o‘rtasidan mos kelardi (`ok` → `xoking`) → qisqa so‘zlar faqat so‘z boshidan.
* Kirill transliteratsiyasida `ъ` dan keyingi `е` → `ye` (подъезд → podyezd).

### Qarorlar
* “Ko‘p o‘qilganlar” va “Eng yuqori baholanganlar” saralashlari Sprint 3’ga ko‘chirildi:
  ular javon va baholash ma’lumotiga tayanadi, hozir ularni ko‘rsatish soxta bo‘lardi.
* “O‘zbek tilidagi kitoblar” alohida katalogi nashrlar (edition) ma’lumotini talab qiladi —
  admin panel va hamkor nashriyotlar bilan birga (Sprint 8).

### Cheklovlar
* “Orqaga” bir daraja tarixni eslaydi (callback 64 bayt); chuqurroqda ierarxik ota-sahifaga qaytadi.
* Haqiqiy Telegram’da sinalmagan (tarmoq yo‘q): muqova ko‘rinishi Telegram rasm havolasini
  yuklay olishiga bog‘liq.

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
