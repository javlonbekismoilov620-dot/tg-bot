# Katalogni to‘ldirish (kontent jamoasi uchun)

Admin panel (Sprint 8) tayyor bo‘lgunga qadar kitoblar JSON fayl orqali qo‘shiladi.

```bash
make import f=../mening_katalogim.json      # faqat yangi kitoblarni qo‘shadi
make import f=../mening_katalogim.json u=1  # mavjudlarini ham fayldagi qiymatlar bilan yangilaydi
```

Import **bitta tranzaksiyada** bajariladi: bitta xato bo‘lsa, hech narsa saqlanmaydi va
xato sababi o‘zbek tilida ko‘rsatiladi. Yozuvlar `slug` bo‘yicha aniqlanadi.

## Boshlang‘ich katalog

`backend/src/marifa/data/catalog_seed.json` — 42 muallif, 49 kitob (o‘zbek va jahon
adabiyoti, psixologiya, falsafa, tarix, ilm-fan, diniy-ma’rifiy, bolalar adabiyoti).

* Faqat aniq faktlar: nom, muallif, hayot yillari, asl til, nashr yili. Tavsiflarni jamoa
  o‘zi yozgan (boshqa manbadan ko‘chirilmagan).
* **Nashrga bog‘liq maydonlar** — sahifalar soni, ISBN, nashriyot, muqova — ataylab bo‘sh:
  ular aniq nashrga tegishli va taxmin qilinmaydi. Ularni nashriyot ma’lumotlari asosida to‘ldiring.
* **O‘qish va xarid manbalari qo‘shilmagan** — har bir havola tekshirilgan va qonuniy bo‘lishi kerak.

## Fayl formati

```json
{
  "authors": [
    {"slug": "abdulla-qodiriy", "name": "Abdulla Qodiriy", "years": "1894–1938", "bio": "…"}
  ],
  "publishers": [
    {"slug": "sharq", "name": "Sharq nashriyoti", "website": "https://…"}
  ],
  "books": [
    {
      "slug": "otkan-kunlar",
      "title": "O‘tkan kunlar",
      "original_title": null,
      "authors": ["abdulla-qodiriy"],
      "categories": ["ozbek-adabiyoti", "badiiy-adabiyot"],
      "tags": ["tarixiy roman", "muhabbat"],
      "description": "…",
      "language": "uz",
      "publication_year": 1926,
      "page_count": 384,
      "isbn": "978-…",
      "publisher": "sharq",
      "cover_url": "https://cdn.…/otkan-kunlar.jpg",
      "sources": [
        {"kind": "buy", "label": "Nashriyot do‘koni", "url": "https://…"},
        {"kind": "read_online", "label": "Rasmiy kutubxona", "url": "https://…"}
      ]
    }
  ]
}
```

| Maydon | Qoida |
|---|---|
| `slug` | Lotin kichik harflar, raqamlar va `-`: `otkan-kunlar` |
| `authors`, `categories` | Mavjud slug’lar (janrlar: `badiiy-adabiyot`, `ozbek-adabiyoti`, `jahon-adabiyoti`, `psixologiya`, `shaxsiy-rivojlanish`, `biznes`, `falsafa`, `tarix`, `ilm-fan`, `diniy-marifiy`, `bolalar-adabiyoti`) |
| `language` | Asarning **asl** tili, ISO 639-1: `uz`, `ru`, `en`, `ar`, `fr`, `de`, … |
| `publication_year` | Birinchi nashr yili; miloddan avvalgi uchun manfiy son |
| `isbn` | ISBN-10 yoki ISBN-13, nazorat raqami tekshiriladi |
| `cover_url`, `url` | Faqat `https://`. Muqova Telegram’da xabar ustida katta rasm sifatida chiqadi |
| `years` | Erkin matn: `1894–1938`, `1947-yilda tug‘ilgan`, `taxm. 780–850` |

## Huquqiy manbalar (`sources`)

| `kind` | Ma’nosi | Talab |
|---|---|---|
| `read_online` | Rasmiy onlayn o‘qish (nashriyot, kutubxona, huquq egasi platformasi) | Havola rasmiy bo‘lishi kerak |
| `buy` | Do‘kon yoki nashriyot sahifasi | — |
| `public_domain_file` | Jamoat mulkidagi asar fayli (PDF/EPUB) | `license_note` majburiy: nima uchun jamoat mulki |
| `licensed_file` | Huquq egasi ruxsati bilan fayl | `license_note` majburiy: ruxsat/shartnoma ma’lumoti |

Fayl manbasi `license_note`siz saqlanmaydi — bu import tekshiruvida ham, ma’lumotlar bazasi
darajasida ham (CHECK constraint) taqiqlangan. Mualliflik huquqi bilan himoyalangan asarlarning
ruxsatsiz fayllari katalogga qo‘shilmaydi.

## Natijasiz qidiruvlar

`/admin` panelida “Ko‘p izlangan, lekin topilmagan” ro‘yxati bor — kitobxonlar izlagan, ammo
katalogda yo‘q kitoblar. Katalogni to‘ldirishni shu ro‘yxatdan boshlash tavsiya etiladi.
