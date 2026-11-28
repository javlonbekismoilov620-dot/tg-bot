"""Botning barcha foydalanuvchiga ko‘rinadigan matnlari (o‘zbek tili, lotin yozuvi).

Qoidalar:
* Tipografiya: o‘ va g‘ uchun `‘` (U+2018), tutuq belgisi uchun `’` (U+2019).
  ASCII apostrof (') ishlatilmaydi — buni `tests/test_texts.py` tekshiradi.
* HTML parse mode. Foydalanuvchi kiritgan har qanday qiymat `html.escape` qilinadi.
* `{app}` o‘rniga konfiguratsiyadagi brend nomi qo‘yiladi.
"""

from __future__ import annotations

from typing import Any

from marifa.config import get_settings
from marifa.core.enums import CoinReason, GoalPeriod, GoalUnit, ReadingInterest


def fmt(template: str, **kwargs: Any) -> str:
    return template.format(app=get_settings().app_name, **kwargs)


# ───────────────────────────── Umumiy ─────────────────────────────

BTN_HOME = "🏠 Bosh menyu"
BTN_BACK = "← Orqaga"
BTN_NEXT = "Davom etish →"
BTN_SAVE = "💾 Saqlash"
BTN_CANCEL = "Bekor qilish"

ERROR_GENERIC = "😔 Kutilmagan xatolik yuz berdi. Iltimos, birozdan so‘ng qayta urinib ko‘ring."
THROTTLED = "⏳ Biroz sekinroq — so‘rovlaringizni navbat bilan bajaryapmiz."
BLOCKED = (
    "⛔️ <b>Hisobingiz vaqtincha cheklangan.</b>\n\n"
    "Batafsil ma’lumot uchun qo‘llab-quvvatlash xizmatiga murojaat qiling."
)
STALE_BUTTON = "Bu tugma eskirgan. Bosh menyudan davom eting."
CANCELLED = "Amal bekor qilindi."
NOTHING_TO_CANCEL = "Bekor qilinadigan amal yo‘q."

FALLBACK = (
    "🤔 Kechirasiz, bu turdagi xabarni tushunmadim.\n\n"
    "Kitob izlash uchun uning nomini yozing yoki bosh menyudan foydalaning."
)
NOT_ONBOARDED = (
    "👋 Avval qisqa ro‘yxatdan o‘tishni yakunlab olaylik — bu bor-yo‘g‘i bir daqiqa vaqt oladi."
)
BTN_RESUME_ONBOARDING = "▶️ Davom etish"
SESSION_RESTARTED = "Sessiya yangilandi — keling, shu qadamdan davom etamiz."

# ───────────────────────────── Buyruqlar ─────────────────────────────

COMMANDS: tuple[tuple[str, str], ...] = (
    ("start", "Boshlash"),
    ("menu", "Bosh menyu"),
    ("profile", "Mening profilim"),
    ("settings", "Sozlamalar"),
    ("help", "Yordam"),
    ("cancel", "Joriy amalni bekor qilish"),
)

BOT_SHORT_DESCRIPTION = "{app} — kitobxonlar uchun raqamli makon."
BOT_DESCRIPTION = (
    "📚 {app} — o‘zbek kitobxonlari uchun raqamli makon.\n\n"
    "Kitoblarni kashf eting, shaxsiy marralar qo‘ying, o‘qish odatingizni kuzating "
    "va foydali faollik uchun Kitob tangalarini to‘plang."
)

HELP = (
    "❓ <b>Yordam</b>\n\n"
    "<b>Buyruqlar</b>\n"
    "/start — boshlash yoki bosh menyu\n"
    "/menu — bosh menyu\n"
    "/profile — mening profilim\n"
    "/settings — sozlamalar\n"
    "/cancel — joriy amalni bekor qilish\n"
    "/help — shu yordam\n\n"
    "Adashib qolsangiz, /menu buyrug‘i sizni doim bosh menyuga qaytaradi."
)
HELP_SUPPORT = "\n\n💬 Savol yoki taklif bo‘lsa: @{support}"

# ───────────────────────────── Onboarding ─────────────────────────────

WELCOME = (
    "✨ <b>{app}</b>\n"
    "<i>Kitobxonlar uchun raqamli makon</i>\n\n"
    "Assalomu alaykum, <b>{name}</b>! 👋\n\n"
    "Bu yerda kitoblar bilan yangi do‘stlik boshlanadi: sevimli asarlaringizni topasiz, "
    "o‘qish odatini shakllantirasiz va har bir sahifa uchun rag‘bat olasiz."
)
BTN_BEGIN = "✨ Boshlash"

INTRO = (
    "📚 <b>{app} sizga nimalar beradi?</b>\n\n"
    "📖 <b>Kutubxona</b> — janrlar, mualliflar va qonuniy o‘qish manbalari\n"
    "🎯 <b>Marralar</b> — shaxsiy maqsadlar va aniq natijalar\n"
    "🪙 <b>Kitob tangalari</b> — foydali odatlar uchun mukofotlar\n"
    "🏆 <b>Yutuqlar va reyting</b> — kitobxonlar orasidagi o‘rningiz\n"
    "🧠 <b>Shaxsiy tavsiyalar</b> — didingizga mos kitoblar\n\n"
    "Profilingizni sozlash bor-yo‘g‘i bir daqiqa vaqt oladi."
)

STEP_HEADER = "<i>{dots}  ·  {step}/{total}</i>"

ASK_NAME = (
    "{header}\n\n"
    "👤 <b>Sizga qanday murojaat qilaylik?</b>\n\n"
    "Telegram’dagi ismingiz — <b>{tg_name}</b>.\n"
    "Shu ism qolsinmi yoki boshqasini yozib yuborasizmi?"
)
ASK_NAME_TYPE = (
    "{header}\n\n👤 <b>Sizga qanday murojaat qilaylik?</b>\n\nIsmingizni yozib yuboring."
)
BTN_KEEP_NAME = "✅ «{name}» qolsin"
NAME_INVALID = (
    "⚠️ Ism 2 tadan 32 tagacha harfdan iborat bo‘lishi kerak. "
    "Raqam, emoji va maxsus belgilar ishlatilmaydi.\n\n"
    "Iltimos, qaytadan yozib yuboring."
)

ASK_INTERESTS = (
    "{header}\n\n"
    "💭 <b>Kitoblardan nimani izlaysiz?</b>\n\n"
    "Bir yoki bir nechta javobni belgilang — tavsiyalar aynan shunga moslashadi."
)
INTERESTS_REQUIRED = "Kamida bitta javobni tanlang"

ASK_GENRES = (
    "{header}\n\n"
    "📚 <b>Sevimli janrlaringiz qaysilar?</b>\n\n"
    "{min} tadan {max} tagacha janrni belgilang.\n"
    "Tanlandi: <b>{count}/{max}</b>"
)
GENRES_REQUIRED = "Kamida bitta janrni tanlang"
GENRES_LIMIT = "Ko‘pi bilan {max} ta janr tanlash mumkin"

ASK_GOAL = (
    "{header}\n\n"
    "🎯 <b>Kitobxonlik maqsadingizni belgilang</b>\n\n"
    "Aniq maqsad — mustahkam odatning boshlanishi. Sizga qaysi biri mos?"
)
BTN_GOAL_CUSTOM = "✍️ O‘z maqsadimni qo‘yaman"
BTN_GOAL_SKIP = "Keyinroq belgilayman"
BTN_GOAL_REMOVE = "🗑 Maqsadni olib tashlash"

ASK_GOAL_PERIOD = "✍️ <b>Shaxsiy maqsad</b>\n\nQaysi davr uchun maqsad qo‘yasiz?"
ASK_GOAL_UNIT = "✍️ <b>Shaxsiy maqsad</b>\n\nNimani hisoblaymiz?"
ASK_GOAL_TARGET = (
    "✍️ <b>{question}</b>\n\n"
    "Raqamni {low}–{high} oralig‘ida yozib yuboring.\n"
    "Masalan: <code>{example}</code>"
)
GOAL_TARGET_INVALID = "⚠️ Iltimos, {low}–{high} oralig‘idagi butun son yozing."

PERIOD_BUTTONS = {
    GoalPeriod.WEEK: "📅 Haftalik",
    GoalPeriod.MONTH: "🗓 Oylik",
    GoalPeriod.YEAR: "📆 Yillik",
}
UNIT_BUTTONS = {
    GoalUnit.BOOKS: "📕 Kitoblar soni",
    GoalUnit.PAGES: "📄 Sahifalar soni",
}
PERIOD_QUESTION_PREFIX = {
    GoalPeriod.WEEK: "Bir haftada",
    GoalPeriod.MONTH: "Bir oyda",
    GoalPeriod.YEAR: "Bir yilda",
}
UNIT_QUESTION_SUFFIX = {
    GoalUnit.BOOKS: "nechta kitob o‘qimoqchisiz?",
    GoalUnit.PAGES: "necha sahifa o‘qimoqchisiz?",
}
PERIOD_GOAL_PREFIX = {
    GoalPeriod.WEEK: "Haftasiga",
    GoalPeriod.MONTH: "Oyiga",
    GoalPeriod.YEAR: "Yiliga",
}
GOAL_BOOKS = "{prefix} {n} ta kitob"
GOAL_PAGES = "{prefix} {n} sahifa"
GOAL_NOT_SET = "hali belgilanmagan"

ASK_PRIVACY = (
    "{header}\n\n"
    "🔐 <b>Profilingizni kimlar ko‘ra oladi?</b>\n\n"
    "🌍 <b>Ommaviy</b> — ismingiz, darajangiz va yutuqlaringiz boshqa kitobxonlarga "
    "ko‘rinadi, reytinglarda ishtirok etasiz.\n"
    "🔒 <b>Yopiq</b> — profilingizni faqat siz ko‘rasiz.\n\n"
    "Bu tanlovni istalgan vaqtda Sozlamalar bo‘limida o‘zgartirishingiz mumkin."
)
BTN_PRIVACY_PUBLIC = "🌍 Ommaviy profil"
BTN_PRIVACY_PRIVATE = "🔒 Yopiq profil"

ONBOARDING_DONE = (
    "🎉 <b>Tabriklaymiz, {name}!</b>\n\n"
    "Profilingiz tayyor — {app} kitobxonlari safiga xush kelibsiz.\n\n"
    "🎯 Maqsad: <b>{goal}</b>\n"
    "📚 Sevimli janrlar: {genres}\n"
    "{privacy}"
    "{bonus}\n\n"
    "<i>Har kuni ozgina o‘qish — katta natijaga olib boruvchi eng ishonchli yo‘l.</i>"
)
ONBOARDING_BONUS = "\n\n🎁 Xush kelibsiz sovg‘asi: <b>+{amount} 🪙 Kitob tangasi</b>"
BTN_TO_MENU = "🏠 Bosh menyuga o‘tish"
ONBOARDING_FINISHED_SCREEN = "✅ Profil sozlandi"

PRIVACY_PUBLIC_LINE = "🌍 Profil: ommaviy"
PRIVACY_PRIVATE_LINE = "🔒 Profil: yopiq"

INTEREST_LABELS: dict[ReadingInterest, tuple[str, str]] = {
    ReadingInterest.KNOWLEDGE: ("📚", "Bilim olish"),
    ReadingInterest.SELF_GROWTH: ("🌱", "O‘zimni rivojlantirish"),
    ReadingInterest.RELAX: ("☕️", "Dam olish va zavqlanish"),
    ReadingInterest.CAREER: ("🚀", "Kasbiy o‘sish"),
    ReadingInterest.INSPIRATION: ("✨", "Ilhom va motivatsiya"),
    ReadingInterest.SPIRITUAL: ("🕊", "Ma’naviy yuksalish"),
}
SELECTED_MARK = "✅"

# ───────────────────────────── Bosh menyu ─────────────────────────────

GREETINGS = {
    "morning": "Xayrli tong",
    "day": "Xayrli kun",
    "evening": "Xayrli kech",
    "night": "Xayrli tun",
}

MAIN_MENU = (
    "🏠 <b>Bosh menyu</b>\n\n"
    "{greeting}, <b>{name}</b>!\n"
    "🪙 {coins} tanga  ·  {level}\n"
    "{goal_line}\n"
    "Bugun qaysi bo‘limdan boshlaymiz?"
)
MAIN_MENU_GOAL_LINE = "🎯 {goal}\n"

MENU_LIBRARY = "📚 Kutubxona"
MENU_SEARCH = "🔍 Kitob izlash"
MENU_RECOMMEND = "🧠 Menga kitob tavsiya qil"
MENU_GOALS = "🎯 Marralarim"
MENU_COINS = "🪙 Kitob tangalari"
MENU_ACHIEVEMENTS = "🏆 Yutuqlar"
MENU_PROFILE = "👤 Mening profilim"
MENU_STATS = "📊 Statistikam"
MENU_READERS = "👥 Kitobxonlar"
MENU_SETTINGS = "⚙️ Sozlamalar"

UPCOMING = (
    "{title}\n\n"
    "<i>🛠 Bu bo‘lim hozir tayyorlanmoqda.</i>\n\n"
    "<b>Tez orada bu yerda:</b>\n"
    "{features}\n\n"
    "Hozircha profilingizni to‘ldirib, maqsadingizni belgilab qo‘yishingiz mumkin."
)

UPCOMING_FEATURES: dict[str, tuple[str, ...]] = {
    "recommend": (
        "Qiziqishlaringiz va o‘qigan kitoblaringiz tahlili",
        "3–5 ta mos kitob va har birini tanlash sababi",
        "Kayfiyat va hajmga qarab tavsiya",
    ),
    "goals": (
        "Kunlik, haftalik, oylik va yillik marralar",
        "Har bir marra uchun progress paneli",
        "Bajarilgan marralar uchun mukofot va badgelar",
    ),
    "achievements": (
        "«Birinchi kitob», «1000 sahifa», «30 kunlik kitobxonlik» va boshqa yutuqlar",
        "Darajali badgelar va maxsus mukofotlar",
    ),
    "stats": (
        "Haftalik, oylik va yillik o‘qish grafiklari",
        "Eng ko‘p o‘qilgan janrlar va o‘qish davomiyligi",
        "Yillik kitobxonlik hisoboti",
    ),
    "readers": (
        "Haftalik, oylik va yillik reytinglar",
        "Kitob sharhlari va muhokamalar",
        "Kitobxonlik klublari va marafonlar",
    ),
}

# ───────────────────────────── Profil ─────────────────────────────

PROFILE = (
    "👤 <b>{name}</b>{username}\n\n"
    "{level_emoji} <b>{level_title}</b>  ·  {level_number}-daraja\n"
    "{bar}  {xp} XP{next_level}\n\n"
    "🪙 Kitob tangalari: <b>{coins}</b>\n"
    "🎯 Maqsad: {goal}\n"
    "📚 Sevimli janrlar: {genres}\n"
    "💭 Qiziqishlar: {interests}\n"
    "{privacy}\n"
    "📅 A’zo bo‘lgan sana: {joined}"
)
PROFILE_NEXT_LEVEL = "\n<i>Keyingi darajagacha {xp} XP</i>"
PROFILE_MAX_LEVEL = "\n<i>Eng yuqori daraja — tabriklaymiz!</i>"
BTN_EDIT_PROFILE = "⚙️ Profilni tahrirlash"
NOT_SELECTED = "tanlanmagan"

# ───────────────────────────── Kitob tangalari ─────────────────────────────

COINS = (
    "🪙 <b>Kitob tangalari</b>\n\n"
    "Balansingiz: <b>{balance}</b> 🪙\n\n"
    "Tangalar foydali kitobxonlik odatlari uchun beriladi. Kelgusida ularni profil "
    "bezaklari, maxsus marafonlar va hamkorlar chegirmalariga sarflash mumkin bo‘ladi."
)
BTN_COINS_HISTORY = "📜 Tarix"
BTN_COINS_RULES = "📘 Qoidalar"

COINS_HISTORY = "📜 <b>Tranzaksiyalar tarixi</b>\n\n{rows}"
COINS_HISTORY_EMPTY = "Hozircha tranzaksiyalar yo‘q."
COINS_HISTORY_ROW = "<b>{amount}</b> 🪙  ·  {reason}\n<i>{when}</i>"
COINS_HISTORY_FOOTER = "\n\n<i>So‘nggi {n} ta tranzaksiya ko‘rsatildi.</i>"

COINS_RULES = (
    "📘 <b>Kitob tangalari qoidalari</b>\n\n"
    "<b>Hozir qanday olish mumkin</b>\n"
    "{active}\n\n"
    "<b>Tez orada</b>\n"
    "{upcoming}\n\n"
    "<b>Muhim</b>\n"
    "• Kitob tangalari — {app} ichidagi rag‘bat ballari. Ular real pul emas, naqd pulga "
    "almashtirilmaydi va boshqa foydalanuvchilarga sotilmaydi.\n"
    "• Har bir mukofot faqat bir marta beriladi, barcha tranzaksiyalar tarixda saqlanadi.\n"
    "• Qoidalarni aylanib o‘tishga urinish (soxta faollik, bir nechta hisob) "
    "tangalarning bekor qilinishiga olib keladi."
)

COIN_REASONS: dict[CoinReason, str] = {
    CoinReason.SIGNUP_BONUS: "Ro‘yxatdan o‘tish bonusi",
    CoinReason.ADMIN_ADJUSTMENT: "Administrator tuzatishi",
    CoinReason.BOOK_FINISHED: "Kitobni o‘qib tugatish",
    CoinReason.DAILY_GOAL: "Kunlik maqsadni bajarish",
    CoinReason.WEEKLY_GOAL: "Haftalik marrani bajarish",
    CoinReason.QUALITY_REVIEW: "Kitobga sifatli sharh yozish",
    CoinReason.QUIZ: "Viktorinalarda qatnashish",
    CoinReason.RECOMMENDED_BOOK: "Tavsiya qilingan kitobni o‘qish",
    CoinReason.EVENT: "Maxsus tadbirda ishtirok",
    CoinReason.PURCHASE: "Xarid",
}

# ───────────────────────────── Sozlamalar ─────────────────────────────

SETTINGS = (
    "⚙️ <b>Sozlamalar</b>\n\n"
    "👤 Ism: <b>{name}</b>\n"
    "🎯 Maqsad: {goal}\n"
    "📚 Janrlar: {genres_count} ta tanlangan\n"
    "💭 Qiziqishlar: {interests_count} ta tanlangan\n"
    "{privacy}\n"
    "🏆 Reytingda ishtirok: {leaderboard}\n\n"
    "O‘zgartirmoqchi bo‘lgan bandni tanlang."
)
YES = "ha"
NO = "yo‘q"

BTN_SET_NAME = "✏️ Ism"
BTN_SET_INTERESTS = "💭 Qiziqishlar"
BTN_SET_GENRES = "📚 Janrlar"
BTN_SET_GOAL = "🎯 Maqsad"
BTN_SET_PROFILE_PUBLIC = "🌍 Profil: ommaviy"
BTN_SET_PROFILE_PRIVATE = "🔒 Profil: yopiq"
BTN_SET_LEADERBOARD_ON = "🏆 Reytingda: ishtirok etaman"
BTN_SET_LEADERBOARD_OFF = "🏆 Reytingda: ishtirok etmayman"
BTN_DELETE_ACCOUNT = "🗑 Hisobni o‘chirish"

SET_ASK_NAME = "✏️ <b>Yangi ismingizni yozib yuboring</b>\n\nHozirgi ism: <b>{name}</b>"
SET_ASK_INTERESTS = (
    "💭 <b>Qiziqishlar</b>\n\nKitoblardan nimani izlashingizni belgilang va saqlang."
)
SET_ASK_GENRES = (
    "📚 <b>Sevimli janrlar</b>\n\n"
    "{min} tadan {max} tagacha janrni belgilang va saqlang.\n"
    "Tanlandi: <b>{count}/{max}</b>"
)
SET_ASK_GOAL = (
    "🎯 <b>Kitobxonlik maqsadi</b>\n\nHozirgi maqsad: <b>{goal}</b>\n\nYangisini tanlang."
)

SAVED = "✅ Saqlandi"
LEADERBOARD_NEEDS_PUBLIC = "Reytingda ishtirok etish uchun avval profilni ommaviy qiling"

DELETE_CONFIRM = (
    "🗑 <b>Hisobni o‘chirish</b>\n\n"
    "Bu amalni ortga qaytarib bo‘lmaydi. Quyidagilar butunlay o‘chiriladi:\n"
    "• profilingiz va sozlamalaringiz;\n"
    "• maqsadlaringiz;\n"
    "• Kitob tangalari balansi va tarixi.\n\n"
    "Qayta ro‘yxatdan o‘tsangiz, xush kelibsiz sovg‘asi qayta berilmaydi.\n\n"
    "Rostdan ham davom etasizmi?"
)
BTN_DELETE_NO = "❌ Yo‘q, qolaman"
BTN_DELETE_YES = "🗑 Ha, o‘chirilsin"
DELETED = (
    "Hisobingiz va unga tegishli barcha ma’lumotlar o‘chirildi.\n\n"
    "Qaytishni istasangiz, /start buyrug‘ini yuboring. Sog‘ bo‘ling! 👋"
)

# ───────────────────────────── Admin ─────────────────────────────

ADMIN_PANEL = (
    "🛡 <b>Admin panel</b>\n\n"
    "👥 Jami foydalanuvchilar: <b>{total}</b>\n"
    "✅ Ro‘yxatdan to‘liq o‘tganlar: <b>{onboarded}</b>\n"
    "🆕 Bugun qo‘shilganlar: <b>{new_today}</b>\n"
    "🔥 So‘nggi 7 kunda faol: <b>{active}</b>\n"
    "⛔️ Cheklanganlar: <b>{blocked}</b>\n"
    "🪙 Tarqatilgan tangalar: <b>{coins}</b>\n\n"
    "<b>Katalog</b>\n"
    "📚 Kitoblar: <b>{books}</b>  ·  ✍️ Mualliflar: <b>{authors}</b>\n"
    "🔍 Qidiruvlar (7 kun): <b>{searches}</b>, natijasiz: <b>{zero}</b>"
    "{zero_queries}\n\n"
    "<i>Yangilandi: {when}</i>"
)
ADMIN_ZERO_QUERIES = "\n\n<b>Ko‘p izlangan, lekin topilmagan:</b>\n{rows}"
ADMIN_ZERO_ROW = "• {query} — {times} marta"
BTN_REFRESH = "🔄 Yangilash"

# ───────────────────────────── Kutubxona ─────────────────────────────

LIBRARY = (
    "📚 <b>Kutubxona</b>\n\n"
    "{books} ta kitob  ·  {authors} ta muallif\n\n"
    "Janrni tanlang yoki to‘plamlardan birini oching.\n"
    "<i>Kitobni topish uchun nomini shunchaki yozib yuboring.</i>"
)
LIBRARY_EMPTY = "📚 <b>Kutubxona</b>\n\nKatalog hozircha bo‘sh — kitoblar tez orada qo‘shiladi."
BTN_NEW = "🆕 Yangi qo‘shilganlar"
BTN_POPULAR = "🔥 Eng mashhurlari"
BTN_TRENDING = "📈 Trenddagi"
BTN_AUTHORS = "✍️ Mualliflar"
BTN_SEARCH = "🔍 Kitob izlash"
BTN_LIBRARY = "📚 Kutubxona"
BTN_PREV = "◀️"
BTN_NEXT_PAGE = "▶️"
FAVORITE_MARK = "⭐"

LIST_HEADER = "{title}\n\n{count} ta kitob{page}"
LIST_PAGE = "  ·  {page}/{pages}-sahifa"
LIST_HINT = "\n\n<i>Batafsil ma’lumot uchun kitobni tanlang.</i>"
LIST_EMPTY_CATEGORY = "Bu janrda hozircha kitob yo‘q."

COLLECTION_TITLES = {
    "new": "🆕 <b>Yangi qo‘shilganlar</b>",
    "pop": "🔥 <b>Eng mashhurlari</b>",
    "trend": "📈 <b>Trenddagi kitoblar</b>",
}
COLLECTION_NOTES = {
    "new": "",
    "pop": "\n<i>Kitob sahifasini ochgan kitobxonlar soni bo‘yicha.</i>",
    "trend": "\n<i>So‘nggi 7 kunda eng ko‘p qiziqish uyg‘otganlar.</i>",
}
COLLECTION_EMPTY = {
    "new": "Katalog hozircha bo‘sh.",
    "pop": (
        "Hozircha ma’lumot yetarli emas. Ro‘yxat kitobxonlar kitob sahifalarini ochgan "
        "sari shakllanadi — birinchilardan bo‘ling!"
    ),
    "trend": (
        "So‘nggi 7 kunda hali hech bir kitob ko‘rilmagan. Kutubxonani ko‘zdan kechiring — "
        "trend aynan sizdan boshlanadi."
    ),
}

BOOK_CARD = (
    "📖 <b>{title}</b>{original}\n✍️ {authors}{description}\n\n{facts}{tags}{viewers}{sources_note}"
)
BOOK_ORIGINAL = "\n<i>{original}</i>"
BOOK_DESCRIPTION = "\n\n<blockquote expandable>{text}</blockquote>"
BOOK_FACT_GENRES = "🏷 Janr: {value}"
BOOK_FACT_YEAR = "📅 Nashr yili: {value}"
BOOK_FACT_LANGUAGE = "🌐 Asl tili: {value}"
BOOK_FACT_PAGES = "📄 Sahifalar: {value}"
BOOK_FACT_PUBLISHER = "🏢 Nashriyot: {value}"
BOOK_FACT_ISBN = "🔢 ISBN: <code>{value}</code>"
BOOK_TAGS = "\n🔖 {value}"
BOOK_VIEWERS = "\n\n👁 {count} kitobxon qiziqdi"
BOOK_NO_SOURCES = "\n\n<i>ℹ️ Bu kitobning qonuniy o‘qish yoki xarid manbalari hali qo‘shilmagan.</i>"
BOOK_HAS_SOURCES = "\n\n<i>Qonuniy o‘qish va xarid manbalari — quyidagi tugmalarda.</i>"
BOOK_NOT_FOUND = "Kitob topilmadi yoki katalogdan olib tashlangan."
YEAR_AD = "{year}-yil"
YEAR_BC = "mil. avv. {year}-yil"

SOURCE_BUTTONS = {
    "read_online": "📖 O‘qish — {label}",
    "buy": "🛒 Sotib olish — {label}",
    "public_domain_file": "⬇️ Yuklab olish — {label}",
    "licensed_file": "⬇️ Yuklab olish — {label}",
}

LANGUAGE_NAMES = {
    "uz": "o‘zbek tili",
    "ru": "rus tili",
    "en": "ingliz tili",
    "es": "ispan tili",
    "fr": "fransuz tili",
    "de": "nemis tili",
    "it": "italyan tili",
    "pt": "portugal tili",
    "ar": "arab tili",
    "fa": "fors tili",
    "tr": "turk tili",
    "el": "qadimgi yunon tili",
    "la": "lotin tili",
    "ky": "qirg‘iz tili",
    "kk": "qozoq tili",
    "tg": "tojik tili",
    "zh": "xitoy tili",
    "ja": "yapon tili",
    "he": "ivrit",
}

AUTHORS_LIST = "✍️ <b>Mualliflar</b>\n\n{count} ta muallif{page}"
AUTHOR_CARD = "✍️ <b>{name}</b>{years}{bio}\n\n📚 Katalogdagi asarlari: <b>{count}</b> ta"
AUTHOR_YEARS = "\n<i>{years}</i>"
AUTHOR_BIO = "\n\n{bio}"
AUTHOR_NOT_FOUND = "Muallif topilmadi."
AUTHOR_BUTTON = "✍️ {name}"

# ───────────────────────────── Qidiruv ─────────────────────────────

SEARCH_PROMPT = (
    "🔍 <b>Kitob izlash</b>\n\n"
    "Kitob nomi, muallif, janr yoki kalit so‘zni yozib yuboring.\n\n"
    "<i>Masalan: O‘tkan kunlar  ·  Hoshimov  ·  tarixiy roman</i>\n\n"
    "Lotin yoki kirill yozuvida, apostrofsiz yoki xato bilan yozsangiz ham "
    "topishga harakat qilamiz."
)
SEARCH_RESULTS = "🔍 «{query}»\n\n{count} ta kitob topildi{page}"
SEARCH_EMPTY = (
    "🔍 «{query}» bo‘yicha hech narsa topilmadi.\n\n"
    "• Nomini boshqacha yoki qisqaroq yozib ko‘ring\n"
    "• Muallif familiyasi bo‘yicha izlang\n"
    "• Kutubxonadan janr bo‘yicha tanlang\n\n"
    "<i>Natijasiz so‘rovlar katalogni to‘ldirishda jamoamizga yordam beradi.</i>"
)
SEARCH_TOO_SHORT = "Kamida 2 ta harf yozing — masalan, kitob nomining bir qismini."
SEARCH_EXPIRED = "Bu qidiruv natijalari eskirgan. Iltimos, qaytadan izlang."
BTN_NEW_SEARCH = "🔍 Yangi qidiruv"
