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
    GoalPeriod.DAY: "☀️ Kunlik",
    GoalPeriod.WEEK: "📅 Haftalik",
    GoalPeriod.MONTH: "🗓 Oylik",
    GoalPeriod.YEAR: "📆 Yillik",
}
UNIT_BUTTONS = {
    GoalUnit.BOOKS: "📕 Kitoblar soni",
    GoalUnit.PAGES: "📄 Sahifalar soni",
}
PERIOD_QUESTION_PREFIX = {
    GoalPeriod.DAY: "Bir kunda",
    GoalPeriod.WEEK: "Bir haftada",
    GoalPeriod.MONTH: "Bir oyda",
    GoalPeriod.YEAR: "Bir yilda",
}
UNIT_QUESTION_SUFFIX = {
    GoalUnit.BOOKS: "nechta kitob o‘qimoqchisiz?",
    GoalUnit.PAGES: "necha sahifa o‘qimoqchisiz?",
}
PERIOD_GOAL_PREFIX = {
    GoalPeriod.DAY: "Kuniga",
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
BTN_OPEN_APP = "📱 Ilovani ochish"
MENU_BUTTON_APP = "Ilova"

UPCOMING = (
    "{title}\n\n"
    "<i>🛠 Bu bo‘lim hozir tayyorlanmoqda.</i>\n\n"
    "<b>Tez orada bu yerda:</b>\n"
    "{features}\n\n"
    "Hozircha profilingizni to‘ldirib, maqsadingizni belgilab qo‘yishingiz mumkin."
)

UPCOMING_FEATURES: dict[str, tuple[str, ...]] = {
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
    "{reading}"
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
    "Tangalar foydali kitobxonlik odatlari uchun beriladi: kitob tugatish, marralar, kunlik "
    "vazifalar va yutuqlar. Ularni 🛍 do‘konda profil bezaklariga sarflash mumkin."
)
BTN_COINS_HISTORY = "📜 Tarix"
BTN_COINS_RULES = "📘 Qoidalar"

COINS_HISTORY = "📜 <b>Tranzaksiyalar tarixi</b>\n\n{rows}"
COINS_HISTORY_EMPTY = "Hozircha tranzaksiyalar yo‘q."
COINS_HISTORY_ROW = "<b>{amount}</b> 🪙  ·  {reason}\n<i>{when}</i>"
COINS_HISTORY_FOOTER = "\n\n<i>So‘nggi {n} ta tranzaksiya ko‘rsatildi.</i>"

COINS_RULES = (
    "📘 <b>Kitob tangalari qoidalari</b>\n\n"
    "<b>Qanday olish mumkin</b>\n"
    "{active}\n\n"
    "{upcoming}"
    "<b>Muhim</b>\n"
    "• Kitob tangalari — {app} ichidagi rag‘bat ballari. Ular real pul emas, naqd pulga "
    "almashtirilmaydi va boshqa foydalanuvchilarga sotilmaydi.\n"
    "• Har bir mukofot faqat bir marta beriladi, barcha tranzaksiyalar tarixda saqlanadi.\n"
    "• Faollik mukofotlari kuniga ko‘pi bilan {cap} 🪙.\n"
    "• Kitob tugatish, marra va yutuq mukofotlari o‘qish jarayoni qayd etilgan kitoblar uchun "
    "beriladi (avval o‘qilgan kitoblarni ro‘yxatga qo‘shish statistikada qoladi).\n"
    "• Qoidalarni aylanib o‘tishga urinish (soxta faollik, bir nechta hisob) "
    "tangalarning bekor qilinishiga olib keladi."
)

COINS_RULES_UPCOMING = "<b>Tez orada</b>\n{items}\n\n"
RULE_AMOUNT_VARIES = "marafon shartiga ko‘ra"

COIN_REASONS: dict[CoinReason, str] = {
    CoinReason.SIGNUP_BONUS: "Ro‘yxatdan o‘tish bonusi",
    CoinReason.ADMIN_ADJUSTMENT: "Administrator tuzatishi",
    CoinReason.BOOK_FINISHED: "Kitobni o‘qib tugatish",
    CoinReason.DAILY_GOAL: "Kunlik maqsadni bajarish",
    CoinReason.WEEKLY_GOAL: "Haftalik marrani bajarish",
    CoinReason.MONTHLY_GOAL: "Oylik marrani bajarish",
    CoinReason.YEARLY_GOAL: "Yillik marrani bajarish",
    CoinReason.DAILY_TASK: "Kunlik vazifa",
    CoinReason.ACHIEVEMENT: "Yutuq",
    CoinReason.REFERRAL: "Do‘stni taklif qilish",
    CoinReason.MARATHON: "Marafonni yakunlash",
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
    "{goals}"
    "{reminder}"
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
BTN_SET_GOAL = "🎯 Marralar"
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
BTN_MOST_READ = "✅ Ko‘p o‘qilganlar"
BTN_TOP_RATED = "⭐ Yuqori baholanganlar"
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
    "read": "✅ <b>Ko‘p o‘qilganlar</b>",
    "rated": "⭐ <b>Eng yuqori baholanganlar</b>",
}
COLLECTION_NOTES = {
    "new": "",
    "pop": "\n<i>Kitob sahifasini ochgan kitobxonlar soni bo‘yicha.</i>",
    "trend": "\n<i>So‘nggi 7 kunda eng ko‘p qiziqish uyg‘otganlar.</i>",
    "read": "\n<i>Kitobxonlar o‘qib tugatgan kitoblar soni bo‘yicha.</i>",
    "rated": "\n<i>Kitobni tugatgan kitobxonlar bergan o‘rtacha baho bo‘yicha.</i>",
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
    "read": (
        "Hali hech kim kitobni tugatgani haqida belgi qo‘ymagan. O‘qib bo‘lgan kitobingizni "
        "javonda «✅ Tugatdim» deb belgilang."
    ),
    "rated": (
        "Hali baholar yo‘q. Kitobni tugatgach, uni 1–5 yulduz bilan baholang — ro‘yxat shu "
        "asosda tuziladi."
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

SOURCE_KIND_NAMES = {
    "read_online": "Rasmiy onlayn o‘qish",
    "buy": "Do‘kon yoki nashriyot",
    "public_domain_file": "Jamoat mulki fayli",
    "licensed_file": "Huquq egasi ruxsati bilan fayl",
}
QUIZ_TOPIC_NAMES = {
    "authors": "Mualliflar",
    "content": "Asarlar mazmuni",
    "history": "Adabiyot tarixi",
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

# ───────────────────────────── Javon ─────────────────────────────

SHELF_STATUS = {
    "reading": "📖 Hozir o‘qiyapman",
    "want": "📌 O‘qimoqchiman",
    "finished": "✅ Tugatdim",
    "later": "⏳ Keyinroq o‘qiyman",
    "favorites": "❤️ Sevimlilarim",
}
SHELF_STATUS_SHORT = {
    "reading": "o‘qiyapman",
    "want": "o‘qimoqchiman",
    "finished": "tugatdim",
    "later": "keyinroq o‘qiyman",
}
BTN_MY_SHELF = "🗂 Mening javonim"
SHELF_HOME = "🗂 <b>Mening javonim</b>\n\n{lines}\n\n<i>Bo‘limni tanlang.</i>"
SHELF_HOME_EMPTY = (
    "🗂 <b>Mening javonim</b>\n\n"
    "Javoningiz hozircha bo‘sh. Kutubxonadan kitob tanlab, «➕ Javonga qo‘shish» tugmasini bosing."
)
SHELF_LINE = "{label} — <b>{count}</b>"
SHELF_SECTION_EMPTY = "Bu bo‘limda hozircha kitob yo‘q."

BOOK_RATING = "⭐ {avg} · {count} ta baho"
BOOK_READERS = "📗 {count} kishi o‘qigan"
BOOK_READING_NOW = "📖 {count} kishi o‘qiyapti"
BOOK_SHELF = "\n\n🗂 <b>Javoningizda:</b> {status}{progress}{favorite}{rating}{note}"
BOOK_SHELF_PROGRESS = " · {page}-sahifa"
BOOK_SHELF_PROGRESS_OF = " · {page}/{total} sahifa"
BOOK_SHELF_FAVORITE = "\n❤️ Sevimlilaringizda"
BOOK_SHELF_RATING = "\n⭐ Bahoyingiz: {stars}"
BOOK_SHELF_NOTE = "\n📝 <i>{note}</i>"

BTN_ADD_TO_SHELF = "➕ Javonga qo‘shish"
BTN_SHELF_STATUS = "{status} ✏️"
BTN_FAVORITE_ON = "❤️ Sevimli"
BTN_FAVORITE_OFF = "🤍 Sevimlilarga"
BTN_LOG_READING = "📖 O‘qiganimni qayd etish"
BTN_RATE = "⭐ Baholash"
BTN_NOTE = "📝 Qayd"
BTN_REMOVE = "🗑 Javondan olib tashlash"

PICK_STATUS = "🗂 <b>{title}</b>\n\nKitobni javoningizning qaysi bo‘limiga qo‘yamiz?"
REMOVE_CONFIRM = (
    "🗑 <b>{title}</b> javoningizdan olib tashlansinmi?\n\n"
    "Holat, bahoyingiz va shaxsiy qaydingiz o‘chiriladi. O‘qish qaydlaringiz statistikada qoladi."
)
BTN_REMOVE_YES = "🗑 Ha, olib tashlash"
BTN_REMOVE_NO = "❌ Yo‘q"
REMOVED = "Kitob javondan olib tashlandi."

RATE_PROMPT = "⭐ <b>{title}</b>\n\nKitob sizga qanchalik yoqdi?"
FINISHED_RATE_PROMPT = (
    "🎉 <b>Tabriklaymiz!</b> «{title}» tugatildi.\n\nKitob sizga qanchalik yoqdi?"
)
BTN_RATE_LATER = "Keyinroq"
RATED = "✅ Bahoyingiz saqlandi"
STARS = {1: "⭐", 2: "⭐⭐", 3: "⭐⭐⭐", 4: "⭐⭐⭐⭐", 5: "⭐⭐⭐⭐⭐"}

NOTE_PROMPT = (
    "📝 <b>{title}</b>\n\n"
    "Bu kitob haqidagi shaxsiy fikringizni yozing — uni faqat siz ko‘rasiz.\n"
    "<i>Ko‘pi bilan {max} belgi.</i>{current}"
)
NOTE_CURRENT = "\n\nHozirgi qayd:\n<blockquote>{note}</blockquote>"
NOTE_INVALID = "⚠️ Qayd bo‘sh bo‘lmasligi va {max} belgidan oshmasligi kerak."
NOTE_SAVED = "✅ Qaydingiz saqlandi"

# ───────────────────────────── O‘qish qaydi ─────────────────────────────

LOG_PICK_BOOK = (
    "📖 <b>O‘qishni qayd etish</b>\n\n"
    "Qaysi kitobni o‘qidingiz? Katalogda bo‘lmagan kitob uchun «Boshqa kitob»ni tanlang."
)
BTN_LOG_OTHER = "📚 Boshqa kitob"
LOG_ASK_PAGES = (
    "📖 <b>{title}</b>\n\n"
    "Bugun nechta sahifa o‘qidingiz?\n"
    "<i>Tugmani tanlang yoki sonni yozib yuboring (1–{max}).</i>"
)
LOG_OTHER_TITLE = "Boshqa kitob"
LOG_PAGES_INVALID = "⚠️ Iltimos, 1–{max} oralig‘idagi butun son yozing."
LOG_ASK_MINUTES = "⏱ <b>{pages} sahifa</b> — ajoyib!\n\nQancha vaqt o‘qidingiz?"
BTN_MINUTES_SKIP = "⏭ Ko‘rsatmayman"
LOG_SAVED = "✅ Qayd etildi: {pages} sahifa{minutes}. Bugun jami: <b>{today}</b> sahifa."
LOG_SAVED_MINUTES = " · {minutes}"
MINUTES_LABEL = "{n} daqiqa"
HOURS_LABEL = "{h} soat"
HOURS_MINUTES_LABEL = "{h} soat {m} daqiqa"

# ───────────────────────────── Statistika ─────────────────────────────

STATS_TITLES = {
    "week": "Bu hafta",
    "month": "Bu oy",
    "year": "Bu yil",
    "all": "Barcha vaqt",
}
STATS_TABS = {"week": "Hafta", "month": "Oy", "year": "Yil", "all": "Umumiy"}
STATS = (
    "📊 <b>Statistikam</b>  ·  {title}\n\n"
    "📄 Sahifalar: <b>{pages}</b>\n"
    "⏱ O‘qish vaqti: <b>{minutes}</b>\n"
    "✅ Tugatilgan kitoblar: <b>{books}</b>\n"
    "{days}"
    "🔥 Uzluksiz o‘qish: <b>{streak}</b> kun  ·  eng yaxshisi: {best}\n"
    "🏷 Eng ko‘p o‘qilgan janr: {genre}"
    "{chart}"
    "{goals}"
)
STATS_DAYS = "📅 O‘qilgan kunlar: <b>{days}</b>/{elapsed}\n"
STATS_DAYS_ALL = "📅 O‘qilgan kunlar: <b>{days}</b>\n"
STATS_NO_GENRE = "—"
STATS_CHART = "\n\n<pre>{rows}</pre>"
STATS_EMPTY_HINT = (
    "\n\n<i>Hali qaydlar yo‘q. Kitob o‘qiganingizda «➕ O‘qishni qayd etish»ni bosing — "
    "grafiklar shu asosda chiziladi.</i>"
)
STATS_GOAL = "\n\n🎯 {goal}: <b>{current}/{target}</b> ({percent}%)\n{bar}"
STATS_GOAL_DONE = " ✅"
BTN_LOG = "➕ O‘qishni qayd etish"
WEEKDAYS_SHORT = ("Du", "Se", "Ch", "Pa", "Ju", "Sh", "Ya")
MONTHS_SHORT = ("Yan", "Fev", "Mar", "Apr", "May", "Iyn", "Iyl", "Avg", "Sen", "Okt", "Noy", "Dek")
WEEK_LABEL = "{n}-hafta"

PROFILE_READING = (
    "📚 O‘qilgan kitoblar: <b>{books}</b>\n"
    "📄 O‘qilgan sahifalar: <b>{pages}</b>\n"
    "🔥 Uzluksiz o‘qish: <b>{streak}</b> kun\n"
)
GOAL_WITH_PROGRESS = "{goal} — {current}/{target}"

# ───────────────────────────── Mukofotlar ─────────────────────────────

REWARD_COINS = "+{n} 🪙"
REWARD_XP = "+{n} XP"
REWARD_XP_LINE = "✨ +{n} XP"
REWARD_BOOK = "🎉 Kitob tugatildi:"
REWARD_UNVERIFIED = (
    "ℹ️ Kitob «Tugatdim» bo‘limiga qo‘shildi. Tanga va yutuqlar o‘qish jarayoni qayd etilgan "
    "kitoblar uchun beriladi."
)
REWARD_TASK = "✅ Vazifa bajarildi: {title}"
REWARD_ALL_TASKS = "🌟 Barcha kunlik vazifalar bajarildi!"
REWARD_GOAL = "🎯 Marra bajarildi: {goal}!"
REWARD_GOAL_SMALL = "🎯 Marra bajarildi: {goal}! Tanga mukofoti kattaroq marralar uchun beriladi."
REWARD_ACHIEVEMENT = "🏆 Yangi yutuq: {emoji} {title}!"
REWARD_QUIZ = "🧩 Viktorina yakunlandi:"
REWARD_MARATHON = "🏃 Marafon marrasi bajarildi: {title}!"
REWARD_RECOMMENDED = "🧠 Tavsiya qilingan kitob o‘qildi:"
REWARD_LEVEL_UP = "⬆️ Yangi daraja: {emoji} {title}!"
REWARD_CAPPED = "ℹ️ Bugungi tanga chegarasiga ({cap} 🪙) yetdingiz — ertaga davom etamiz!"

# ───────────────────────────── Marralarim ─────────────────────────────

GOALS = "🎯 <b>Marralarim</b>\n\n{items}\n\n🏁 Bajarilgan marralar: <b>{completed}</b>{hint}"
GOALS_EMPTY = (
    "🎯 <b>Marralarim</b>\n\n"
    "Hali marra yo‘q. Kichikdan boshlang — masalan, «Kuniga 20 sahifa». Bir vaqtda kunlik, "
    "haftalik, oylik va yillik marralar qo‘yish mumkin."
)
GOAL_ITEM = "<b>{goal}</b>{done}\n{bar}  {current}/{target} · {percent}%\n<i>{period_note}</i>"
GOAL_DONE_MARK = " ✅"
GOAL_PERIOD_NOTES = {
    "day": "bugun",
    "week": "shu hafta",
    "month": "shu oy",
    "year": "shu yil",
}
GOALS_HINT = (
    "\n\n<i>Marraga o‘qish qayd etilgan kitoblar hisoblanadi. Har davrda bajarilgan marra uchun "
    "tanga va XP beriladi.</i>"
)
BTN_GOAL_ADD = "➕ Marra qo‘shish"
BTN_GOAL_DELETE = "🗑 Marrani o‘chirish"
BTN_DAILY_TASKS = "📅 Bugungi vazifalar"
GOAL_ADD_PROMPT = (
    "➕ <b>Yangi marra</b>\n\n"
    "Tayyor marrani tanlang yoki o‘zingiznikini qo‘ying. Xuddi shu davr va o‘lchovdagi eski marra "
    "yangisi bilan almashtiriladi."
)
GOAL_DELETE_PROMPT = "🗑 <b>Qaysi marrani o‘chiramiz?</b>\n\nBajarilganlar tarixi saqlanib qoladi."
GOALS_LIMIT = "Bir vaqtda ko‘pi bilan 5 ta marra bo‘lishi mumkin"
GOAL_ADDED = "✅ Marra qo‘shildi"
GOAL_DELETED = "Marra o‘chirildi"

TASKS = "📅 <b>Bugungi vazifalar</b>\n\n{items}\n\nBajarildi: <b>{done}/{total}</b>{bonus}"
TASK_ITEM = "{mark} {emoji} {title}{progress} — +{coins} 🪙"
TASK_PROGRESS = " ({value})"
TASKS_BONUS = "\n<i>Hammasini bajarsangiz yana +{coins} 🪙 bonus.</i>"
TASKS_ALL_DONE = "\n🌟 <i>Barchasi bajarildi — ajoyib kun!</i>"
TASK_DONE_MARK = "✅"
TASK_OPEN_MARK = "▫️"
MAIN_MENU_TASKS_LINE = "📅 Bugungi vazifalar: {done}/{total}\n"

# ───────────────────────────── Yutuqlar ─────────────────────────────

ACHIEVEMENTS = "🏆 <b>Yutuqlar</b>  ·  {unlocked}/{total}\n\n{items}"
ACHIEVEMENT_UNLOCKED = "✅ {emoji} <b>{title}</b> — {tier}\n<i>{when}</i>"
ACHIEVEMENT_LOCKED = "🔒 {emoji} {title} — {description}\n{bar}  {progress}/{threshold}"
TIER_NAMES = {"bronze": "bronza", "silver": "kumush", "gold": "oltin", "diamond": "olmos"}
PROFILE_ACHIEVEMENTS = "🏆 Yutuqlar: <b>{unlocked}</b>/{total}\n"

# ───────────────────────────── Do‘kon ─────────────────────────────

BTN_SHOP = "🛍 Do‘kon"
SHOP = (
    "🛍 <b>Tanga do‘koni</b>\n\n"
    "Balansingiz: <b>{balance}</b> 🪙\n\n"
    "Profil bezaklari — ismingiz yonida reyting va profilingizda ko‘rinadi.\n\n"
    "{items}\n\n"
    "<i>Hamkorlar chegirmalari va maxsus marafonlar hamkor nashriyotlar qo‘shilgach paydo bo‘ladi.</i>"
)
SHOP_ITEM = "{emoji} <b>{title}</b> — {price} 🪙{state}"
SHOP_OWNED = "  ·  olingan"
SHOP_WORN = "  ·  taqilgan ✅"
SHOP_BUY = "{emoji} {title} — {price} 🪙"
SHOP_WEAR = "{emoji} {title}: taqish"
SHOP_UNWEAR = "{emoji} {title}: yechish"
SHOP_CONFIRM = (
    "🛍 <b>{emoji} {title}</b>\n\nNarxi: <b>{price}</b> 🪙\nBalansingiz: <b>{balance}</b> 🪙\n\n"
    "Sotib olinsinmi? Bezak darhol profilingizda ko‘rinadi."
)
BTN_BUY_YES = "✅ Sotib olish"
SHOP_BOUGHT = "✅ Xarid amalga oshdi"
SHOP_NOT_ENOUGH = "Tangalar yetarli emas. Kitob o‘qib, marralarni bajarib yana to‘plang!"
SHOP_ALREADY = "Bu buyum sizda allaqachon bor"

# ───────────────────────────── Eslatmalar ─────────────────────────────

BTN_SET_REMINDER_ON = "🔔 Eslatma: {time}"
BTN_SET_REMINDER_OFF = "🔕 Eslatma: o‘chiq"
SET_REMINDER = (
    "🔔 <b>O‘qish eslatmasi</b>\n\n"
    "Har kuni tanlangan vaqtda (Toshkent vaqti) eslatamiz — faqat o‘sha kuni hali o‘qish qayd "
    "etilmagan bo‘lsa."
)
BTN_REMINDER_OFF = "🔕 O‘chirish"
REMINDER = (
    "🔔 <b>Kitob vaqti!</b>\n\n"
    "Bugun hali o‘qish qayd etilmagan.{streak} Atigi 10 sahifa ham odatni mustahkamlaydi."
)
REMINDER_STREAK = " Uzluksiz o‘qish seriyangiz — <b>{days}</b> kun, uni saqlab qoling!"
SETTINGS_REMINDER_LINE = "🔔 Eslatma: {value}\n"
SETTINGS_GOALS_LINE = "🎯 Marralar: {count} ta faol\n"
OFF = "o‘chiq"

# ───────────────────────────── 👥 Kitobxonlar ─────────────────────────────

READERS = (
    "👥 <b>Kitobxonlar</b>\n\n"
    "Reytinglar, sharhlar, klublar va marafonlar — kitobxonlar hamjamiyati shu yerda.\n"
    "{privacy_hint}"
)
READERS_PRIVATE_HINT = "\n<i>Profilingiz yopiq — reytinglarda ko‘rinmaysiz. Buni ⚙️ Sozlamalarda o‘zgartirish mumkin.</i>"
BTN_LEADERBOARD = "🏆 Reytinglar"
BTN_CLUBS = "👥 Klublar"
BTN_MARATHONS = "🏃 Marafonlar"
BTN_QUIZ = "🧩 Viktorina"
BTN_INVITE = "🤝 Do‘stni taklif qilish"
BTN_READERS = "👥 Kitobxonlar"

LEADERBOARD = "🏆 <b>Reyting</b>  ·  {metric}  ·  {period}\n\n{rows}{me}"
LEADERBOARD_ROW = "{place} {name} — <b>{value}</b>"
LEADERBOARD_EMPTY = "Bu davrda hali hech kim yo‘q — birinchi bo‘ling!"
LEADERBOARD_ME = "\n\n<b>Sizning o‘rningiz:</b> {rank}-o‘rin — {value}"
LEADERBOARD_ME_NONE = "\n\n<i>Siz bu reytingda hali yo‘qsiz.</i>"
LEADERBOARD_ME_HIDDEN = "\n\n<i>Reytingda ishtirok etmaysiz (⚙️ Sozlamalar).</i>"
LEADERBOARD_METRICS = {
    "pages": "📄 Sahifalar",
    "books": "📚 Kitoblar",
    "active": "🔥 Faollik",
    "reviews": "💬 Foydali sharhlar",
}
LEADERBOARD_UNITS = {"pages": "sahifa", "books": "kitob", "active": "kun", "reviews": "ovoz"}
LEADERBOARD_PERIODS = {"week": "Hafta", "month": "Oy", "year": "Yil"}
MEDALS = {1: "🥇", 2: "🥈", 3: "🥉"}

PUBLIC_PROFILE = (
    "👤 <b>{name}</b>\n"
    "{level_emoji} {level_title}  ·  {level_number}-daraja\n\n"
    "📚 O‘qilgan kitoblar: <b>{books}</b>\n"
    "📄 Sahifalar: <b>{pages}</b>\n"
    "🏆 Yutuqlar: <b>{achievements}</b>\n"
    "💬 Sharhlar: <b>{reviews}</b>"
    "{recent}"
)
PUBLIC_PROFILE_RECENT = "\n\n<b>So‘nggi o‘qilganlar:</b>\n{items}"
PROFILE_IS_PRIVATE = "🔒 Bu kitobxonning profili yopiq."

# ───────────────────────────── 💬 Sharhlar ─────────────────────────────

BTN_REVIEWS = "💬 Sharhlar ({count})"
BTN_WRITE_REVIEW = "✍️ Sharh yozish"
BTN_EDIT_REVIEW = "✏️ Sharhimni tahrirlash"
BTN_DELETE_REVIEW = "🗑 Sharhimni o‘chirish"
REVIEWS = "💬 <b>«{title}» haqida sharhlar</b>{page}\n\n{items}"
REVIEWS_EMPTY = "💬 <b>«{title}» haqida sharhlar</b>\n\nHali sharh yo‘q. Birinchi bo‘ling!"
REVIEW_ITEM = "<b>{n}.</b> {author}{stars}\n<blockquote expandable>{text}</blockquote>👍 {helpful}"
REVIEW_STARS = " · {stars}"
BTN_HELPFUL = "👍 {n}-sharh foydali"
BTN_HELPFUL_ON = "✅ {n}-sharh foydali"
BTN_REPORT = "⚠️ {n}"
REVIEW_PROMPT = (
    "✍️ <b>«{title}» haqida sharh</b>\n\n"
    "Kitob sizga nimasi bilan yoqdi yoki yoqmadi? Kimga tavsiya qilasiz?\n"
    "<i>Kamida {min} belgi. Havola va reklama mumkin emas. Sharh ismingiz bilan ommaga ko‘rinadi.</i>"
    "{current}"
)
REVIEW_REJECTED = {
    "too_short": "⚠️ Sharh juda qisqa — kamida {min} belgi va bir nechta jumla yozing.",
    "too_long": "⚠️ Sharh juda uzun — ko‘pi bilan {max} belgi.",
    "links": "⚠️ Sharhda havola, @username yoki reklama bo‘lishi mumkin emas.",
    "spam": "⚠️ Sharh spamga o‘xshaydi. Iltimos, oddiy matn yozing.",
    "caps": "⚠️ Iltimos, faqat bosh harflarda yozmang.",
    "not_on_shelf": "⚠️ Sharh yozish uchun kitobni avval javoningizga qo‘shing.",
    "daily_limit": "⚠️ Bugun ko‘p sharh yozdingiz. Ertaga davom eting!",
    "hidden": "⚠️ Sharhingiz moderatsiya tufayli yashirilgan va tahrirlab bo‘lmaydi.",
    "book": "⚠️ Kitob topilmadi.",
}
REVIEW_PUBLISHED = "✅ Sharhingiz e’lon qilindi"
REVIEW_UPDATED = "✅ Sharhingiz yangilandi"
REVIEW_DELETED = "Sharhingiz o‘chirildi"
REVIEW_OWN_VOTE = "O‘z sharhingizga ovoz bera olmaysiz"
REPORT_PROMPT = "⚠️ <b>Shikoyat sababi</b>\n\nNima uchun bu sharh qoidalarga zid?"
REPORT_REASONS = {
    "spam": "Spam yoki reklama",
    "abuse": "Haqorat",
    "spoiler": "Spoyler",
    "other": "Boshqa",
}
REPORT_SENT = "✅ Shikoyatingiz moderatorlarga yuborildi"
REPORT_DUPLICATE = "Siz bu sharh haqida allaqachon xabar bergansiz"
ANONYMOUS_READER = "Kitobxon"

# ───────────────────────────── 🧩 Viktorina ─────────────────────────────

QUIZ_HOME = (
    "🧩 <b>Viktorina</b>\n\n"
    "Kunlik — 5 savol, haftalik — 10 savol. Har bir viktorinani bir marta ishlash mumkin; "
    "{min} va undan ko‘p to‘g‘ri javob uchun +{coins} 🪙.\n\n"
    "📈 Sizning natijangiz: <b>{correct}</b>/{answered} to‘g‘ri javob, {finished} ta viktorina."
)
BTN_QUIZ_DAILY = "☀️ Kunlik viktorina"
BTN_QUIZ_WEEKLY = "📅 Haftalik viktorina"
QUIZ_DONE_MARK = " ✅"
QUIZ_QUESTION = "🧩 <b>Savol {n}/{total}</b>\n\n{question}"
QUIZ_FEEDBACK_RIGHT = "✅ <b>To‘g‘ri!</b>"
QUIZ_FEEDBACK_WRONG = "❌ <b>Noto‘g‘ri.</b> To‘g‘ri javob: <b>{answer}</b>"
QUIZ_EXPLANATION = "\n<i>{text}</i>"
BTN_QUIZ_NEXT = "Keyingi savol →"
BTN_QUIZ_RESULT = "Natijani ko‘rish →"
QUIZ_RESULT = (
    "🧩 <b>Viktorina yakunlandi</b>\n\nNatija: <b>{correct}/{total}</b> to‘g‘ri javob.{verdict}"
)
QUIZ_VERDICT_GREAT = "\n\n🌟 Ajoyib bilim!"
QUIZ_VERDICT_OK = "\n\n👍 Yaxshi natija!"
QUIZ_VERDICT_LOW = "\n\n📚 Kitoblar sizni kutmoqda — keyingi safar albatta yaxshiroq bo‘ladi!"
QUIZ_ALREADY = "Bu viktorinani allaqachon ishlagansiz. Natija: {correct}/{total}."
QUIZ_EMPTY = "Hozircha savollar yo‘q."

# ───────────────────────────── 👥 Klublar va 🏃 Marafonlar ─────────────────────────────

CLUBS = "👥 <b>Kitobxonlik klublari</b>\n\n{items}"
CLUBS_EMPTY = (
    "👥 <b>Kitobxonlik klublari</b>\n\n"
    "Hozircha ochiq klublar yo‘q. Klublar jamoamiz tomonidan Telegram guruhlari bilan birga ochiladi."
)
CLUB_ITEM = "• <b>{name}</b> — {members} a’zo"
CLUB_CARD = "👥 <b>{name}</b>\n\n{description}👤 A’zolar: <b>{members}</b>{book}{member}"
CLUB_BOOK = "\n📖 Hozir o‘qilayotgan kitob: <b>{title}</b>"
CLUB_MEMBER = "\n\n✅ Siz bu klub a’zosisiz"
BTN_CLUB_JOIN = "➕ Klubga qo‘shilish"
BTN_CLUB_LEAVE = "🚪 Klubdan chiqish"
BTN_CLUB_CHAT = "💬 Klub guruhi"
BTN_CLUB_BOOK = "📖 Kitobni ochish"

MARATHONS = "🏃 <b>Kitobxonlik marafonlari</b>\n\n{items}"
MARATHONS_EMPTY = (
    "🏃 <b>Kitobxonlik marafonlari</b>\n\n"
    "Hozircha faol marafon yo‘q. Yangi marafonlar e’lon qilinganda shu yerda paydo bo‘ladi."
)
MARATHON_ITEM = "• <b>{title}</b> — {dates}"
MARATHON_CARD = (
    "🏃 <b>{title}</b>\n\n{description}"
    "🎯 Marra: <b>{target}</b>\n"
    "📅 Muddat: {dates}\n"
    "🎁 Mukofot: <b>+{reward} 🪙</b>\n"
    "👤 Ishtirokchilar: <b>{participants}</b>"
    "{progress}{standings}"
)
MARATHON_PROGRESS = "\n\n<b>Sizning natijangiz:</b> {current}/{target}\n{bar}{done}"
MARATHON_DONE = " ✅ bajarildi!"
MARATHON_UPCOMING = "\n\n<i>Marafon {start} kuni boshlanadi — oldindan qo‘shilishingiz mumkin.</i>"
MARATHON_STANDINGS = "\n\n<b>Yetakchilar:</b>\n{rows}"
BTN_MARATHON_JOIN = "🏁 Qatnashaman"
MARATHON_JOINED = "✅ Marafonga qo‘shildingiz. Omad!"
MARATHON_UNITS = {"pages": "{n} sahifa", "books": "{n} ta kitob"}

# ───────────────────────────── 🤝 Taklif ─────────────────────────────

INVITE = (
    "🤝 <b>Do‘stni taklif qilish</b>\n\n"
    "Kitob sevar do‘stlaringizni {app}ga taklif qiling. Do‘stingiz qo‘shilib, birinchi marta "
    "o‘qishni qayd etganida sizga <b>+{coins} 🪙</b> beriladi (oyiga {limit} tagacha).\n\n"
    "Sizning havolangiz:\n<code>{link}</code>\n\n"
    "👥 Taklif qilganlaringiz: <b>{invited}</b>  ·  faol: <b>{active}</b>\n"
    "🪙 Topilgan tangalar: <b>{earned}</b>"
)
BTN_SHARE = "📤 Ulashish"
SHARE_TEXT = "📚 {app} — kitobxonlar uchun raqamli makon. Men shu yerda kitob o‘qiyapman, qo‘shil!"

# ───────────────────────────── 🛡 Moderatsiya ─────────────────────────────

MODERATION = "🛡 <b>Moderatsiya</b>  ·  ochiq shikoyatlar: {open}\n\n{item}"
MODERATION_EMPTY = "🛡 <b>Moderatsiya</b>\n\nOchiq shikoyatlar yo‘q. 👌"
MODERATION_ITEM = (
    "📖 <b>{book}</b>\n👤 {author}\n⚠️ Shikoyatlar: <b>{reports}</b> ({reasons})\n"
    "Holat: {status}\n\n<blockquote expandable>{text}</blockquote>"
)
MODERATION_STATUS = {"published": "ko‘rinadi", "hidden": "yashirilgan"}
BTN_MOD_KEEP = "✅ Qoldirish"
BTN_MOD_HIDE = "🚫 Yashirish"
BTN_MOD_BAN = "⛔️ Yashirish va bloklash"
MODERATED = "✅ Qaror saqlandi"

# ───────────────────────────── 🧠 Kitob tavsiyasi ─────────────────────────────

REC_INTRO = (
    "🧠 <b>Kitob tavsiyasi</b>\n\n"
    "5 ta qisqa savolga javob bering — qiziqishlaringiz, sevimli janrlaringiz va o‘qigan "
    "kitoblaringizni hisobga olib, sizga mos 3–5 ta kitob tanlab beraman. Har birining nega "
    "mosligini ham yozaman.\n\n"
    "{provider}\n\n"
    "📖 <b>Kun kitobi</b> — har kuni siz uchun alohida tanlanadigan bitta kitob.\n\n"
    "{bonus}"
)
REC_PROVIDER_AI = "✨ Tavsiyalarni sun’iy intellekt tanlaydi — faqat katalogimizdagi kitoblardan."
REC_PROVIDER_RULES = (
    "📚 Tavsiyalar javoblaringiz, profilingiz va kitobxonlar baholari asosida tanlanadi."
)
REC_BONUS = (
    "🪙 Tavsiya qilingan kitobni {days} kun ichida o‘qib tugatsangiz — <b>+{coins}</b> tanga va "
    "<b>+{xp}</b> XP bonus (o‘qishni javonda qayd etib boring)."
)

REC_STEP = "🧠 <b>Kitob tavsiyasi</b>  ·  {step}/5\n\n{question}"
REC_Q_WANT = "Bugun nima o‘qishni xohlaysiz?"
REC_Q_GENRE = "Qaysi janr yoqadi?\n\n<i>⭐ — sevimli janrlaringiz</i>"
REC_Q_TOPIC = "Qaysi mavzu qiziqtiradi?"
REC_Q_LENGTH = "Kitob hajmi qanday bo‘lsin?"
REC_Q_MOOD = "Hozir qanday kayfiyatdasiz?"
REC_TOPIC_PROMPT = (
    "🧠 <b>Kitob tavsiyasi</b>  ·  3/5\n\n"
    "✍️ Qaysi mavzu haqida o‘qimoqchisiz? Bir-ikki so‘z bilan yozing.\n\n"
    "<i>Masalan: do‘stlik, sabr, vatan, koinot</i>"
)
REC_TOPIC_INVALID = "Mavzuni {min}–{max} belgi oralig‘ida, oddiy so‘zlar bilan yozing."

REC_WANT_OPTIONS = {
    "f": "📖 Badiiy asar",
    "k": "🔬 Bilim beruvchi kitob",
    "g": "🌱 O‘zini rivojlantirish",
}
REC_TOPIC_OPTIONS = {
    "l": "❤️ Muhabbat va oila",
    "h": "🏛 Tarix",
    "p": "🧠 Inson ruhiyati",
    "m": "💰 Pul va muvaffaqiyat",
    "s": "🔭 Ilm va koinot",
}
REC_LENGTH_OPTIONS = {
    "s": "📄 Qisqa (200 sahifagacha)",
    "m": "📘 O‘rtacha (200–450 sahifa)",
    "l": "📚 Katta (450 sahifadan ko‘p)",
}
REC_MOOD_OPTIONS = {
    "l": "☀️ Yengil, iliq narsa",
    "d": "🌊 Chuqur o‘ylantiradigan",
    "v": "🗺 Hayajonli, sarguzashtli",
    "u": "🔥 Ruhlantiradigan",
}
BTN_ANY = "🤷 Farqi yo‘q"
BTN_REC_OWN_TOPIC = "✍️ O‘zim yozaman"

REC_LOADING = (
    "⏳ <b>Sizga mos kitoblarni tanlayapman…</b>\n\nBu bir necha soniya vaqt olishi mumkin."
)
REC_RESULT = "🧠 <b>Siz uchun tanlangan kitoblar</b>\n\n{items}\n\n{note}\n\n{bonus}"
REC_ITEM = "{n}. <b>{title}</b>{authors}\n<i>{reason}</i>"
REC_NOTE_AI = "✨ Sun’iy intellekt javoblaringiz va profilingiz asosida tanladi."
REC_NOTE_RULES = "📚 Javoblaringiz, sevimli janrlaringiz va kitobxonlar baholari asosida tanlandi."
REC_NOTE_FALLBACK = (
    "📚 Sun’iy intellekt hozir javob bermadi, shuning uchun javoblaringiz va profilingiz "
    "asosida tanlandi."
)
REC_NOTE_LIMIT = (
    "📚 Bugungi AI tavsiyalar chegarasi tugadi, shu sababli bu safar javoblaringiz va "
    "profilingiz asosida tanlandi. Ertaga AI yana ishlaydi."
)
REC_EMPTY = (
    "🧠 <b>Kitob tavsiyasi</b>\n\n"
    "Hozircha tavsiya qiladigan yangi kitob qolmadi: mos kitoblarning barchasi javoningizda "
    "yoki yaqinda tavsiya qilingan. Javoblarni o‘zgartirib ko‘ring."
)
REC_NOT_FOUND = "Bu tavsiya topilmadi — savollarni qaytadan boshlaymiz."
REC_DAILY_NOTICE = "📖 <b>Kun kitobi</b> — bugun siz uchun tanlandi. Ertaga yangisi bo‘ladi."
REC_DAILY_EMPTY = "Hozircha kun kitobini tanlab bo‘lmadi: katalogdagi kitoblar javoningizda."
BTN_REC_START = "▶️ Savollarni boshlash"
BTN_REC_DAILY = "📖 Kun kitobi"
BTN_REC_LAST = "🕘 Oxirgi tavsiyalar"
BTN_REC_MORE = "🔄 Boshqa variantlar"
BTN_REC_RESTART = "🧠 Qaytadan tanlash"
