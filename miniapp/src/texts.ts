/**
 * Mini App’ning barcha matnlari — o‘zbek lotin yozuvida, to‘g‘ri tipografiya bilan
 * (o‘, g‘ — ‘ belgisi; tutuq — ’ belgisi). Backend testi bu faylni ham tekshiradi.
 */
import type { BookSort, Metric, Period, ShelfSection, ShelfStatus, StatsRange } from "./api/types";

export const T = {
  appName: "MARIFA",
  loading: "Yuklanmoqda…",
  retry: "Qayta urinish",
  errorTitle: "Nimadir xato ketdi",
  errorText: "Internet aloqasini tekshirib, qayta urinib ko‘ring.",
  notFound: "Topilmadi",
  more: "Yana ko‘rsatish",
  save: "Saqlash",
  cancel: "Bekor qilish",
  close: "Yopish",
  all: "Hammasi",

  tabs: { home: "Bosh sahifa", library: "Kutubxona", shelf: "Javon", stats: "Statistika", profile: "Profil" },

  outside: {
    title: "Ilovani Telegram ichida oching",
    text: "MARIFA Mini App faqat Telegram orqali ishlaydi — botdagi «📱 Ilovani ochish» tugmasini bosing.",
  },
  expired: {
    title: "Sessiya muddati tugadi",
    text: "Ilovani yopib, bot orqali qaytadan oching.",
  },
  notOnboarded: {
    title: "Avval botda ro‘yxatdan o‘ting",
    text: "Bir daqiqalik tanishuvdan so‘ng shaxsiy javon, marralar va tavsiyalar ochiladi.",
    button: "Botga qaytish",
  },
  blocked: { title: "Hisob cheklangan", text: "Savollar bo‘lsa, qo‘llab-quvvatlash xizmatiga yozing." },

  greetings: { morning: "Xayrli tong", day: "Xayrli kun", evening: "Xayrli kech", night: "Xayrli tun" },

  home: {
    coins: "tanga",
    level: "daraja",
    toNext: (xp: string) => `Keyingi darajagacha ${xp} XP`,
    maxLevel: "Eng yuqori daraja!",
    streak: (n: number) => `${n} kunlik seriya`,
    streakNone: "Seriyani bugun boshlang",
    readToday: "Bugun o‘qildi",
    notReadToday: "Bugun hali o‘qilmadi",
    goal: "Asosiy marra",
    noGoal: "Marra belgilanmagan",
    setGoal: "Marra qo‘yish",
    tasks: "Bugungi vazifalar",
    dailyBook: "Kun kitobi",
    dailyBookHint: "Bugun siz uchun tanlandi",
    reading: "Hozir o‘qiyapman",
    readingEmpty: "Javoningizda o‘qilayotgan kitob yo‘q — kutubxonadan tanlang.",
    log: "Qayd etish",
    quick: { recommend: "Tavsiya", achievements: "Yutuqlar", leaderboard: "Reyting", coins: "Tangalar" },
  },

  library: {
    title: "Kutubxona",
    search: "Kitob yoki muallif nomi…",
    categories: "Janrlar",
    books: (n: string) => `${n} ta kitob`,
    empty: "Hech narsa topilmadi. Boshqacha yozib ko‘ring — lotin yoki kirill, farqi yo‘q.",
    emptyCollection:
      "Bu to‘plam kitobxonlarning haqiqiy faolligi (ko‘rishlar, o‘qishlar, baholar) asosida shakllanadi — hozircha bo‘sh.",
    results: (n: string) => `${n} ta natija`,
    sorts: {
      new: "Yangi",
      popular: "Ommabop",
      trending: "Trendda",
      most_read: "Ko‘p o‘qilgan",
      top_rated: "Yuqori baholangan",
    } satisfies Record<BookSort, string>,
  },

  book: {
    year: "Nashr yili",
    language: "Til",
    pages: "Sahifalar",
    publisher: "Nashriyot",
    isbn: "ISBN",
    readers: (n: string) => `${n} kishi o‘qigan`,
    readingNow: (n: string) => `${n} kishi o‘qiyapti`,
    viewers: (n: string) => `${n} marta ko‘rilgan`,
    rating: (avg: string, n: string) => `${avg} · ${n} ta baho`,
    addToShelf: "Javonga qo‘shish",
    changeStatus: "Holatni o‘zgartirish",
    remove: "Javondan olib tashlash",
    favorite: "Sevimli",
    favoriteOn: "Sevimlilarda",
    rate: "Bahoyingiz",
    log: "O‘qishni qayd etish",
    sources: "Qayerdan o‘qish mumkin",
    noSources:
      "Bu kitob uchun hozircha qonuniy manba qo‘shilmagan. Kutubxona yoki kitob do‘konlaridan so‘rab ko‘ring.",
    description: "Kitob haqida",
    authorBooks: "Muallifning boshqa kitoblari",
    reviews: (n: string) => `Sharhlar (${n})`,
    noReviews: "Hali sharh yo‘q. Sharhni botda yozishingiz mumkin.",
    helpful: (n: string) => `👍 ${n}`,
    removed: "Javondan olib tashlandi",
    sourceKinds: {
      public_domain_file: "Bepul (jamoat mulki)",
      licensed_file: "Ruxsat etilgan fayl",
      read_online: "Onlayn o‘qish",
      buy: "Sotib olish",
    } as Record<string, string>,
  },

  shelfStatus: {
    reading: "Hozir o‘qiyapman",
    want: "O‘qimoqchiman",
    finished: "Tugatdim",
    later: "Keyinroq o‘qiyman",
    favorites: "Sevimlilarim",
  } satisfies Record<ShelfSection, string>,
  shelfEmoji: { reading: "📖", want: "📌", finished: "✅", later: "⏳", favorites: "❤️" } satisfies Record<
    ShelfSection,
    string
  >,
  shelf: {
    title: "Mening javonim",
    empty: "Bu bo‘limda hozircha kitob yo‘q.",
    toLibrary: "Kutubxonaga o‘tish",
    page: (n: string) => `${n}-sahifa`,
    finishedOn: (date: string) => `${date} tugatilgan`,
  },

  log: {
    title: "O‘qishni qayd etish",
    pages: "Necha sahifa o‘qidingiz?",
    minutes: "Necha daqiqa? (ixtiyoriy)",
    submit: "Qayd etish",
    done: (n: string) => `Bugun jami: ${n} sahifa`,
    invalid: "Sahifa sonini 1 dan 1000 gacha kiriting.",
  },

  stats: {
    title: "Statistika",
    ranges: { week: "Hafta", month: "Oy", year: "Yil", all: "Hammasi" } satisfies Record<StatsRange, string>,
    pages: "Sahifa",
    minutes: "Daqiqa",
    books: "Kitob",
    days: "O‘qilgan kun",
    chartTitle: { week: "Kunlar bo‘yicha sahifalar", month: "Kunlar bo‘yicha sahifalar", year: "Oylar bo‘yicha sahifalar" },
    chartEmpty: "Bu davrda hali o‘qish qayd etilmagan.",
    tableLabel: "Grafik ma’lumotlari",
    streak: "Seriya",
    best: (n: number) => `eng uzuni — ${n} kun`,
    topCategory: "Eng ko‘p o‘qilgan janr",
    goals: "Marralar",
  },

  goals: {
    title: "Marralarim",
    empty: "Hali marra yo‘q. Kichik va aniq marra qo‘yish — odat shakllantirishning eng yaxshi yo‘li.",
    add: "Yangi marra",
    archive: "O‘chirish",
    done: "Bajarildi",
    completed: (n: number) => `Jami bajarilgan marralar: ${n}`,
    periods: { day: "Kunlik", week: "Haftalik", month: "Oylik", year: "Yillik" } as Record<string, string>,
    prefix: { day: "Kuniga", week: "Haftasiga", month: "Oyiga", year: "Yiliga" } as Record<string, string>,
    units: { books: "Kitoblar soni", pages: "Sahifalar soni" } as Record<string, string>,
    target: "Maqsad",
    tooMany: "Bir vaqtda ko‘pi bilan 5 ta faol marra bo‘lishi mumkin.",
    invalid: "Bu davr uchun maqsad chegaradan tashqarida.",
  },

  achievements: {
    title: "Yutuqlar",
    unlocked: (n: number, total: number) => `${n} / ${total} ochilgan`,
    on: (date: string) => `${date} ochilgan`,
    tiers: { bronze: "bronza", silver: "kumush", gold: "oltin", diamond: "olmos" } as Record<string, string>,
  },

  leaderboard: {
    title: "Reyting",
    metrics: {
      pages: "Sahifalar",
      books: "Kitoblar",
      active: "Faollik",
      reviews: "Foydali sharhlar",
    } satisfies Record<Metric, string>,
    units: { pages: "sahifa", books: "kitob", active: "kun", reviews: "ovoz" } satisfies Record<Metric, string>,
    periods: { week: "Hafta", month: "Oy", year: "Yil" } satisfies Record<Period, string>,
    empty: "Bu davrda hali hech kim yo‘q — birinchi bo‘ling!",
    me: "Sizning o‘rningiz",
    meNone: "Siz bu reytingda hali yo‘qsiz.",
    hidden: "Reytingda ishtirok etmaysiz — profil sozlamalarida yoqish mumkin.",
    privacy: "Reytingda faqat rozilik bergan kitobxonlar ko‘rinadi.",
  },

  profile: {
    title: "Profil",
    memberSince: (date: string) => `A’zo bo‘lgan sana: ${date}`,
    bestStreak: "Eng uzun seriya",
    interests: "Qiziqishlar",
    genres: "Sevimli janrlar",
    settings: "Sozlamalar",
    public: "Ommaviy profil",
    publicHint: "Boshqa kitobxonlar profilingiz va o‘qiganlaringizni ko‘ra oladi",
    leaderboard: "Reytingda ishtirok etish",
    leaderboardHint: "Ismingiz reyting jadvallarida ko‘rinadi",
    reminder: "Kundalik eslatma",
    reminderOff: "O‘chiq",
    saved: "Saqlandi",
    coins: "Kitob tangalari",
    achievements: "Yutuqlar",
    goals: "Marralar",
    editInBot: "Ism, qiziqish va janrlarni botdagi «⚙️ Sozlamalar» bo‘limida o‘zgartirish mumkin.",
  },

  interests: {
    knowledge: "📚 Bilim olish",
    self_growth: "🌱 O‘zimni rivojlantirish",
    relax: "☕️ Dam olish va zavqlanish",
    career: "🚀 Kasbiy o‘sish",
    inspiration: "✨ Ilhom va motivatsiya",
    spiritual: "🕊 Ma’naviy yuksalish",
  } as Record<string, string>,

  coins: {
    title: "Kitob tangalari",
    balance: "Balans",
    history: "So‘nggi amallar",
    empty: "Hali tranzaksiya yo‘q.",
    disclaimer: "Kitob tangalari real pul emas va naqd pulga almashtirilmaydi.",
  },

  recommend: {
    title: "Kitob tavsiyasi",
    intro:
      "5 ta qisqa savolga javob bering — qiziqishlaringiz va o‘qiganlaringizni hisobga olib, 3–5 ta mos kitob tanlab beraman.",
    start: "Boshlash",
    step: (n: number) => `${n}/5`,
    any: "Farqi yo‘q",
    ownTopic: "O‘zim yozaman",
    ownTopicPlaceholder: "Masalan: do‘stlik, sabr, vatan",
    next: "Davom etish",
    back: "Orqaga",
    loading: "Sizga mos kitoblarni tanlayapman…",
    results: "Siz uchun tanlangan kitoblar",
    byAi: "Sun’iy intellekt javoblaringiz va profilingiz asosida tanladi.",
    byRules: "Javoblaringiz, sevimli janrlaringiz va kitobxonlar baholari asosida tanlandi.",
    byFallback: "Sun’iy intellekt hozir javob bermadi, shuning uchun javoblaringiz asosida tanlandi.",
    byLimit: "Bugungi AI tavsiyalar chegarasi tugadi, bu safar javoblaringiz asosida tanlandi.",
    more: "Boshqa variantlar",
    restart: "Qaytadan tanlash",
    empty: "Hozircha tavsiya qiladigan yangi kitob qolmadi. Javoblarni o‘zgartirib ko‘ring.",
    bonus: "Tavsiya qilingan kitobni 90 kun ichida o‘qib tugatsangiz — +10 🪙 va +20 XP.",
    questions: {
      want: "Bugun nima o‘qishni xohlaysiz?",
      genre: "Qaysi janr yoqadi?",
      topic: "Qaysi mavzu qiziqtiradi?",
      length: "Kitob hajmi qanday bo‘lsin?",
      mood: "Hozir qanday kayfiyatdasiz?",
    },
    want: { fiction: "📖 Badiiy asar", knowledge: "🔬 Bilim beruvchi kitob", growth: "🌱 O‘zini rivojlantirish" },
    topic: {
      love: "❤️ Muhabbat va oila",
      history: "🏛 Tarix",
      psyche: "🧠 Inson ruhiyati",
      money: "💰 Pul va muvaffaqiyat",
      science: "🔭 Ilm va koinot",
    },
    length: { short: "📄 Qisqa (200 sahifagacha)", medium: "📘 O‘rtacha (200–450)", long: "📚 Katta (450+)" },
    mood: {
      light: "☀️ Yengil, iliq narsa",
      deep: "🌊 Chuqur o‘ylantiradigan",
      adventure: "🗺 Hayajonli, sarguzashtli",
      uplifting: "🔥 Ruhlantiradigan",
    },
  },
} as const;

export const SHELF_STATUSES: readonly ShelfStatus[] = ["reading", "want", "finished", "later"];
export const SHELF_SECTIONS: readonly ShelfSection[] = ["reading", "want", "finished", "later", "favorites"];
