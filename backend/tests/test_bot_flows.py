"""Bot oxirigacha (e2e): foydalanuvchi kabi xabar yuborib, tugmalarni matni bo‘yicha bosamiz."""

from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from marifa.bot import texts, ui
from marifa.bot.callbacks import Act, OnbCb
from marifa.bot.views.screens import MENU_LAYOUT
from marifa.core.economy import SIGNUP_BONUS
from marifa.db.models import CoinTransaction, ReadingGoal, User, UserFavoriteCategory
from tests.telegram_harness import BotHarness

UID = 555_001
ADMIN_UID = 900_001  # conftest: ADMIN_IDS


async def get_user(session: AsyncSession, telegram_id: int) -> User | None:
    session.expire_all()
    return (
        await session.execute(select(User).where(User.telegram_id == telegram_id))
    ).scalar_one_or_none()


async def onboard(h: BotHarness, uid: int = UID, *, public: bool = True) -> None:
    await h.send(uid, "/start")
    await h.click(uid, texts.BTN_BEGIN)
    await h.click(uid, texts.BTN_NEXT)
    await h.click(uid, texts.BTN_KEEP_NAME.format(name="Javlonbek"))
    await h.click(uid, "📚 Bilim olish")
    await h.click(uid, texts.BTN_NEXT)
    await h.click(uid, "📖 Badiiy adabiyot")
    await h.click(uid, "📜 Tarix")
    await h.click(uid, texts.BTN_NEXT)
    await h.click(uid, "Yiliga 12 ta kitob")
    await h.click(uid, texts.BTN_PRIVACY_PUBLIC if public else texts.BTN_PRIVACY_PRIVATE)


# ───────────────────────────── Onboarding ─────────────────────────────


async def test_full_onboarding_flow(harness: BotHarness, session: AsyncSession) -> None:
    h = harness
    await h.send(UID, "/start")
    assert "Assalomu alaykum, <b>Javlonbek</b>" in h.last_text(UID)

    await h.click(UID, texts.BTN_BEGIN)
    assert "sizga nimalar beradi" in h.last_text(UID)

    await h.click(UID, texts.BTN_NEXT)
    assert "Sizga qanday murojaat qilaylik" in h.last_text(UID)
    assert "1/5" in h.last_text(UID)

    # O‘z ismini yozadi (yaroqsizi rad etiladi)
    await h.send(UID, "J4vl0n")
    assert h.last_text(UID) == texts.NAME_INVALID
    await h.send(UID, "Javlon")
    assert "Kitoblardan nimani izlaysiz" in h.last_text(UID)

    # Tanlovsiz davom etib bo‘lmaydi
    await h.click(UID, texts.BTN_NEXT)
    assert h.last_toast(UID)[0] == texts.INTERESTS_REQUIRED
    await h.click(UID, "📚 Bilim olish")
    assert "✅ Bilim olish" in h.labels(UID)
    await h.click(UID, "☕️ Dam olish va zavqlanish")
    await h.click(UID, texts.BTN_NEXT)
    assert "Sevimli janrlaringiz" in h.last_text(UID)

    await h.click(UID, "🇺🇿 O‘zbek adabiyoti")
    await h.click(UID, "📜 Tarix")
    assert "Tanlandi: <b>2/5</b>" in h.last_text(UID)
    await h.click(UID, texts.BTN_NEXT)
    assert "Kitobxonlik maqsadingizni" in h.last_text(UID)

    await h.click(UID, "Yiliga 24 ta kitob")
    assert "Profilingizni kimlar ko‘ra oladi" in h.last_text(UID)

    await h.click(UID, texts.BTN_PRIVACY_PUBLIC)
    done = h.last(UID)
    assert "Tabriklaymiz, Javlon!" in done.text
    assert f"+{SIGNUP_BONUS} 🪙" in done.text
    assert "Yiliga 24 ta kitob" in done.text
    assert done.effect_id == ui.CONFETTI_EFFECT_ID

    user = await get_user(session, UID)
    assert user is not None and user.is_onboarded
    assert user.display_name == "Javlon"
    assert user.coin_balance == SIGNUP_BONUS
    assert user.is_profile_public and user.show_in_leaderboard
    assert sorted(user.interests) == ["knowledge", "relax"]
    assert await session.scalar(select(func.count()).select_from(UserFavoriteCategory)) == 2
    goal = (await session.execute(select(ReadingGoal))).scalar_one()
    assert (goal.period, goal.unit, goal.target) == ("year", "books", 24)

    await h.click(UID, texts.BTN_TO_MENU)
    menu = h.last_text(UID)
    assert "Bosh menyu" in menu and f"🪙 {SIGNUP_BONUS} tanga" in menu
    assert "🎯 Yiliga 24 ta kitob" in menu


async def test_custom_goal_and_back_navigation(harness: BotHarness, session: AsyncSession) -> None:
    h = harness
    await h.send(UID, "/start")
    await h.click(UID, texts.BTN_BEGIN)
    await h.click(UID, texts.BTN_NEXT)
    await h.click(UID, texts.BTN_KEEP_NAME.format(name="Javlonbek"))
    await h.click(UID, texts.BTN_BACK)
    assert "Sizga qanday murojaat qilaylik" in h.last_text(UID)
    await h.click(UID, texts.BTN_KEEP_NAME.format(name="Javlonbek"))
    await h.click(UID, "🚀 Kasbiy o‘sish")
    await h.click(UID, texts.BTN_NEXT)

    # Janrlar limiti: 6-tasi qabul qilinmaydi
    for label in (
        "📖 Badiiy adabiyot",
        "🇺🇿 O‘zbek adabiyoti",
        "🌍 Jahon adabiyoti",
        "🧠 Psixologiya",
        "💼 Biznes",
        "📜 Tarix",
    ):
        await h.click(UID, label)
    assert h.last_toast(UID)[0] == texts.GENRES_LIMIT.format(max=5)
    assert "Tanlandi: <b>5/5</b>" in h.last_text(UID)
    await h.click(UID, texts.BTN_NEXT)

    await h.click(UID, texts.BTN_GOAL_CUSTOM)
    await h.click(UID, texts.PERIOD_BUTTONS["week"])
    await h.click(UID, texts.UNIT_BUTTONS["pages"])
    assert "Bir haftada necha sahifa o‘qimoqchisiz?" in h.last_text(UID)
    await h.send(UID, "abc")
    assert "10–3 000" in h.last_text(UID) or "10–3000" in h.last_text(UID)
    await h.send(UID, "150")
    assert "Profilingizni kimlar ko‘ra oladi" in h.last_text(UID)

    await h.click(UID, texts.BTN_PRIVACY_PRIVATE)
    user = await get_user(session, UID)
    assert user is not None and user.is_onboarded
    assert not user.is_profile_public and not user.show_in_leaderboard
    goal = (await session.execute(select(ReadingGoal))).scalar_one()
    assert (goal.period, goal.unit, goal.target, goal.preset_code) == ("week", "pages", 150, None)


async def test_goal_can_be_skipped(harness: BotHarness, session: AsyncSession) -> None:
    h = harness
    await h.send(UID, "/start")
    await h.click(UID, texts.BTN_BEGIN)
    await h.click(UID, texts.BTN_NEXT)
    await h.click(UID, texts.BTN_KEEP_NAME.format(name="Javlonbek"))
    await h.click(UID, "📚 Bilim olish")
    await h.click(UID, texts.BTN_NEXT)
    await h.click(UID, "📜 Tarix")
    await h.click(UID, texts.BTN_NEXT)
    await h.click(UID, texts.BTN_GOAL_SKIP)
    await h.click(UID, texts.BTN_PRIVACY_PUBLIC)
    assert texts.GOAL_NOT_SET in h.last_text(UID)
    assert await session.scalar(select(func.count()).select_from(ReadingGoal)) == 0


async def test_double_tap_on_finish_awards_bonus_once(
    harness: BotHarness, session: AsyncSession
) -> None:
    h = harness
    await onboard(h)
    # Eski “Ommaviy profil” tugmasini qayta yuboramiz (masalan, tarmoq takrori)
    await h.press(UID, OnbCb(act=Act.PRIVACY.value, val="public").pack())
    assert h.last_toast(UID)[0] == texts.STALE_BUTTON
    assert await session.scalar(select(func.count()).select_from(CoinTransaction)) == 1


async def test_stale_onboarding_buttons_restart_gracefully(harness: BotHarness) -> None:
    h = harness
    await h.send(UID, "/start")
    # Holatsiz (masalan, bot qayta ishga tushgan) janr tugmasi
    await h.press(UID, OnbCb(act=Act.GENRE.value, val="1").pack())
    assert h.last_toast(UID)[0] == texts.SESSION_RESTARTED
    assert "Sizga qanday murojaat qilaylik" in h.last_text(UID)


async def test_unonboarded_user_is_guided_back(harness: BotHarness) -> None:
    h = harness
    await h.send(UID, "salom")
    assert h.last_text(UID) == texts.NOT_ONBOARDED
    await h.send(UID, "/profile")
    assert h.last_text(UID) == texts.NOT_ONBOARDED
    await h.click(UID, texts.BTN_RESUME_ONBOARDING)
    assert "Sizga qanday murojaat qilaylik" in h.last_text(UID)


# ───────────────────────────── Bosh menyu ─────────────────────────────


async def test_every_main_menu_button_responds(harness: BotHarness) -> None:
    h = harness
    await onboard(h)
    await h.send(UID, "/start")
    for row in MENU_LAYOUT:
        for label, _section in row:
            await h.click(UID, label)
            screen = h.last(UID)
            assert screen.text, label
            assert texts.BTN_HOME in [text for text, _ in screen.buttons()], label
            await h.click(UID, texts.BTN_HOME)
            assert "Bosh menyu" in h.last_text(UID)


async def test_profile_and_coins(harness: BotHarness) -> None:
    h = harness
    await onboard(h)
    await h.send(UID, "/profile")
    profile = h.last_text(UID)
    assert "👤 <b>Javlonbek</b>" in profile
    assert "Yangi kitobxon" in profile and "1-daraja" in profile
    assert f"Kitob tangalari: <b>{SIGNUP_BONUS}</b>" in profile
    assert "Badiiy adabiyot, Tarix" in profile
    assert "Bilim olish" in profile
    assert texts.PRIVACY_PUBLIC_LINE in profile

    await h.click(UID, texts.BTN_HOME)
    await h.click(UID, texts.MENU_COINS)
    assert f"Balansingiz: <b>{SIGNUP_BONUS}</b>" in h.last_text(UID)
    await h.click(UID, texts.BTN_COINS_HISTORY)
    assert f"+{SIGNUP_BONUS}</b> 🪙  ·  Ro‘yxatdan o‘tish bonusi" in h.last_text(UID)
    await h.click(UID, texts.BTN_BACK)
    await h.click(UID, texts.BTN_COINS_RULES)
    rules = h.last_text(UID)
    assert "real pul emas" in rules and f"+{SIGNUP_BONUS} 🪙" in rules


async def test_unknown_message_after_onboarding(harness: BotHarness) -> None:
    h = harness
    await onboard(h)
    await h.send_sticker(UID)
    assert h.last_text(UID) == texts.FALLBACK
    # Erkin matn — qidiruv so‘rovi
    await h.send(UID, "qandaydir matn")
    assert "hech narsa topilmadi" in h.last_text(UID)
    await h.send(UID, "/start")
    assert "Bosh menyu" in h.last_text(UID)


async def test_help_and_cancel(harness: BotHarness) -> None:
    h = harness
    await h.send(UID, "/help")
    assert "Yordam" in h.last_text(UID)
    await h.send(UID, "/start")
    await h.click(UID, texts.BTN_BEGIN)
    await h.click(UID, texts.BTN_NEXT)
    await h.send(UID, "/cancel")
    assert texts.CANCELLED in [s.text for s in h.fake.chat(UID).screens.values()]
    assert h.last_text(UID) == texts.NOT_ONBOARDED


# ───────────────────────────── Sozlamalar ─────────────────────────────


async def test_settings_flow(harness: BotHarness, session: AsyncSession) -> None:
    h = harness
    await onboard(h)
    await h.send(UID, "/settings")
    assert "Sozlamalar" in h.last_text(UID)

    # Ism
    await h.click(UID, texts.BTN_SET_NAME)
    await h.send(UID, "<script>")
    assert h.last_text(UID) == texts.NAME_INVALID
    await h.send(UID, "Javlonbek Ismoilov")
    assert h.last_text(UID).startswith(texts.SAVED)
    assert "Ism: <b>Javlonbek Ismoilov</b>" in h.last_text(UID)

    # Profilni yopish → reyting ham o‘chadi; yopiq profilda reytingni yoqib bo‘lmaydi
    await h.click(UID, texts.BTN_SET_PROFILE_PUBLIC)
    assert texts.BTN_SET_PROFILE_PRIVATE in h.labels(UID)
    await h.click(UID, texts.BTN_SET_LEADERBOARD_OFF)
    assert h.last_toast(UID) == (texts.LEADERBOARD_NEEDS_PUBLIC, True)
    await h.click(UID, texts.BTN_SET_PROFILE_PRIVATE)
    await h.click(UID, texts.BTN_SET_LEADERBOARD_OFF)
    assert texts.BTN_SET_LEADERBOARD_ON in h.labels(UID)

    # Qiziqishlar: hammasini olib tashlab saqlab bo‘lmaydi
    await h.click(UID, texts.BTN_SET_INTERESTS)
    await h.click(UID, "✅ Bilim olish")
    await h.click(UID, texts.BTN_SAVE)
    assert h.last_toast(UID)[0] == texts.INTERESTS_REQUIRED
    await h.click(UID, "🕊 Ma’naviy yuksalish")
    await h.click(UID, texts.BTN_SAVE)
    assert h.last_toast(UID)[0] == texts.SAVED

    # Janrlar
    await h.click(UID, texts.BTN_SET_GENRES)
    await h.click(UID, "🏛 Falsafa")
    await h.click(UID, texts.BTN_SAVE)
    assert "Janrlar: 3 ta tanlangan" in h.last_text(UID)

    # Maqsad: shaxsiy, keyin olib tashlash
    await h.click(UID, texts.BTN_SET_GOAL)
    await h.click(UID, texts.BTN_GOAL_CUSTOM)
    await h.click(UID, texts.PERIOD_BUTTONS["month"])
    await h.click(UID, texts.UNIT_BUTTONS["books"])
    await h.send(UID, "4")
    assert "Maqsad: Oyiga 4 ta kitob" in h.last_text(UID)
    await h.click(UID, texts.BTN_SET_GOAL)
    await h.click(UID, texts.BTN_GOAL_REMOVE)
    assert f"Maqsad: {texts.GOAL_NOT_SET}" in h.last_text(UID)

    user = await get_user(session, UID)
    assert user is not None
    assert user.display_name == "Javlonbek Ismoilov"
    assert user.interests == ["spiritual"]
    # yopildi → qayta ochildi → reytingga qo‘shildi
    assert user.is_profile_public and user.show_in_leaderboard


async def test_account_deletion(harness: BotHarness, session: AsyncSession) -> None:
    h = harness
    await onboard(h)
    await h.send(UID, "/settings")
    await h.click(UID, texts.BTN_DELETE_ACCOUNT)
    await h.click(UID, texts.BTN_DELETE_NO)
    assert "Sozlamalar" in h.last_text(UID)
    await h.click(UID, texts.BTN_DELETE_ACCOUNT)
    await h.click(UID, texts.BTN_DELETE_YES)
    assert h.last_text(UID) == texts.DELETED
    assert await get_user(session, UID) is None

    # Qaytgan foydalanuvchi onboarding’dan qayta o‘tadi, ammo bonus berilmaydi
    await onboard(h)
    assert "Xush kelibsiz sovg‘asi" not in h.last_text(UID)
    user = await get_user(session, UID)
    assert user is not None and user.is_onboarded and user.coin_balance == 0


# ───────────────────────────── Xavfsizlik ─────────────────────────────


async def test_blocked_user_is_stopped(harness: BotHarness, session: AsyncSession) -> None:
    h = harness
    await onboard(h)
    user = await get_user(session, UID)
    assert user is not None
    user.is_blocked = True
    await session.commit()
    await h.send(UID, "/start")
    assert h.last_text(UID) == texts.BLOCKED


async def test_admin_panel_requires_role(harness: BotHarness) -> None:
    h = harness
    await onboard(h)
    await h.send(UID, "/admin")
    assert "«/admin»" not in h.last_text(UID)
    assert h.last_text(UID) == texts.FALLBACK  # mavjudligi oshkor qilinmaydi

    await onboard(h, ADMIN_UID)
    await h.send(ADMIN_UID, "/admin")
    panel = h.last_text(ADMIN_UID)
    assert "Admin panel" in panel
    assert "Jami foydalanuvchilar: <b>2</b>" in panel
    assert f"Tarqatilgan tangalar: <b>{2 * SIGNUP_BONUS}</b>" in panel
    await h.click(ADMIN_UID, texts.BTN_REFRESH)
    assert "Admin panel" in h.last_text(ADMIN_UID)


async def test_group_chats_are_ignored(harness: BotHarness, session: AsyncSession) -> None:
    await harness.send(UID, "/start", chat_type="group")
    assert harness.fake.requests == []
    assert await get_user(session, UID) is None


async def test_html_in_telegram_name_is_escaped(harness: BotHarness) -> None:
    await harness.send(UID, "/start", first_name="<b>Hacker</b>")
    assert "&lt;b&gt;Hacker&lt;/b&gt;" in harness.last_text(UID)
