"""Admin API (RBAC): har bir endpoint serverda rol bilan himoyalangan, har bir o‘zgarish auditda.

Rollar: `moderator` — shikoyatlar; `admin` — katalog, foydalanuvchilar, tangalar, xabarlar,
hamjamiyat, audit; `superadmin` — rollar (servis qatlamida tekshiriladi).
"""

from __future__ import annotations

from datetime import datetime
from typing import Annotated, Any, Literal

from fastapi import APIRouter, Depends, Header, HTTPException, Query, status
from pydantic import BaseModel, Field, StringConstraints

from marifa.api.deps import CurrentUser, SessionDep, SettingsDep, require_role
from marifa.api.schemas import AuthorRefOut, SourceOut
from marifa.bot import texts
from marifa.core.economy import ADMIN_MAX_ADJUSTMENT
from marifa.core.enums import UserRole
from marifa.db.models import Book, Broadcast, SourceKind, User
from marifa.services import admin_catalog, admin_community, admin_users, broadcasts, coins, reviews
from marifa.services.admin_catalog import AuthorForm, BookForm, CategoryForm
from marifa.services.admin_community import ClubForm, MarathonForm, QuizForm
from marifa.services.admin_users import PermissionDenied
from marifa.services.exceptions import InsufficientCoinsError, InvalidInputError
from marifa.services.stats import platform_stats

router = APIRouter(prefix="/api/v1/admin", tags=["admin"])

ModeratorDep = Annotated[CurrentUser, Depends(require_role(UserRole.MODERATOR))]
AdminDep = Annotated[CurrentUser, Depends(require_role(UserRole.ADMIN))]
Page = Annotated[int, Query(ge=0, le=10_000)]


def _fail(exc: InvalidInputError) -> HTTPException:
    if isinstance(exc, PermissionDenied):
        return HTTPException(status.HTTP_403_FORBIDDEN, str(exc))
    if "not found" in str(exc):
        return HTTPException(status.HTTP_404_NOT_FOUND, str(exc))
    return HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, str(exc))


# ───────────────────────────── Statistika ─────────────────────────────


class PlatformStatsOut(BaseModel):
    total_users: int
    onboarded_users: int
    new_today: int
    active_7d: int
    blocked_users: int
    coins_issued: int
    books: int
    authors: int
    searches_7d: int
    zero_result_7d: int
    open_reports: int = 0


@router.get("/stats", response_model=PlatformStatsOut)
async def read_stats(_: AdminDep, session: SessionDep, settings: SettingsDep) -> PlatformStatsOut:
    stats = await platform_stats(session, settings.tz)
    return PlatformStatsOut(
        total_users=stats.total_users,
        onboarded_users=stats.onboarded_users,
        new_today=stats.new_today,
        active_7d=stats.active_7d,
        blocked_users=stats.blocked_users,
        coins_issued=stats.coins_issued,
        books=stats.books,
        authors=stats.authors,
        searches_7d=stats.searches_7d,
        zero_result_7d=stats.zero_result_7d,
        open_reports=await reviews.open_reports_count(session),
    )


# ───────────────────────────── Ma’lumotnomalar ─────────────────────────────


class OptionOut(BaseModel):
    code: str
    name: str


class AdminMetaOut(BaseModel):
    languages: list[OptionOut]
    source_kinds: list[OptionOut]
    quiz_topics: list[OptionOut]
    file_kinds: list[str]


@router.get("/meta", response_model=AdminMetaOut)
async def read_meta(_: ModeratorDep) -> AdminMetaOut:
    """Formalar uchun ro‘yxatlar — nomlar bot bilan bir xil manbadan."""
    return AdminMetaOut(
        languages=[OptionOut(code=code, name=name) for code, name in texts.LANGUAGE_NAMES.items()],
        source_kinds=[OptionOut(code=k, name=v) for k, v in texts.SOURCE_KIND_NAMES.items()],
        quiz_topics=[OptionOut(code=k, name=v) for k, v in texts.QUIZ_TOPIC_NAMES.items()],
        file_kinds=[SourceKind.PUBLIC_DOMAIN_FILE.value, SourceKind.LICENSED_FILE.value],
    )


# ───────────────────────────── Kitoblar ─────────────────────────────


class AdminBookRow(BaseModel):
    id: int
    title: str
    authors: list[AuthorRefOut]
    publication_year: int | None
    cover_url: str | None
    is_published: bool


class AdminBookPage(BaseModel):
    items: list[AdminBookRow]
    page: int
    pages: int
    total: int


class AdminSourceOut(SourceOut):
    license_note: str | None


class AdminBookOut(BaseModel):
    id: int
    slug: str
    title: str
    original_title: str | None
    description: str | None
    language: str | None
    publication_year: int | None
    page_count: int | None
    isbn: str | None
    cover_url: str | None
    is_published: bool
    authors: list[AuthorRefOut]
    category_ids: list[int]
    tags: list[str]
    sources: list[AdminSourceOut]


def _book_row(book: Book) -> AdminBookRow:
    return AdminBookRow(
        id=book.id, title=book.title, publication_year=book.publication_year,
        cover_url=book.cover_url, is_published=book.is_published,
        authors=[AuthorRefOut(id=a.id, name=a.name) for a in book.authors],
    )  # fmt: skip


def _book_out(book: Book) -> AdminBookOut:
    return AdminBookOut(
        id=book.id, slug=book.slug, title=book.title, original_title=book.original_title,
        description=book.description, language=book.language,
        publication_year=book.publication_year, page_count=book.page_count, isbn=book.isbn,
        cover_url=book.cover_url, is_published=book.is_published,
        authors=[AuthorRefOut(id=a.id, name=a.name) for a in book.authors],
        category_ids=[c.id for c in book.categories],
        tags=[t.name for t in book.tags],
        sources=[
            AdminSourceOut(kind=s.kind, label=s.label, url=s.url, license_note=s.license_note)
            for s in book.sources
        ],
    )  # fmt: skip


@router.get("/books", response_model=AdminBookPage)
async def list_books(
    _: AdminDep,
    session: SessionDep,
    q: Annotated[str, Query(max_length=100)] = "",
    page: Page = 0,
) -> AdminBookPage:
    result = await admin_catalog.list_books(session, query=q, page=page)
    return AdminBookPage(
        items=[_book_row(b) for b in result.items], page=result.page, pages=result.pages,
        total=result.total,
    )  # fmt: skip


@router.get("/books/{book_id}", response_model=AdminBookOut)
async def get_book(book_id: int, _: AdminDep, session: SessionDep) -> AdminBookOut:
    book = await admin_catalog.get_book(session, book_id)
    if book is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "book not found")
    return _book_out(book)


@router.post("/books", response_model=AdminBookOut, status_code=status.HTTP_201_CREATED)
async def create_book(form: BookForm, current: AdminDep, session: SessionDep) -> AdminBookOut:
    try:
        return _book_out(await admin_catalog.create_book(session, actor=current.user, form=form))
    except InvalidInputError as exc:
        raise _fail(exc) from exc


@router.put("/books/{book_id}", response_model=AdminBookOut)
async def update_book(
    book_id: int, form: BookForm, current: AdminDep, session: SessionDep
) -> AdminBookOut:
    try:
        book = await admin_catalog.update_book(
            session, actor=current.user, book_id=book_id, form=form
        )
    except InvalidInputError as exc:
        raise _fail(exc) from exc
    return _book_out(book)


class AdminAuthorOut(BaseModel):
    id: int
    name: str
    years: str | None


@router.get("/authors", response_model=list[AdminAuthorOut])
async def search_authors(
    _: AdminDep, session: SessionDep, q: Annotated[str, Query(max_length=100)] = ""
) -> list[AdminAuthorOut]:
    found = await admin_catalog.search_authors(session, q)
    return [AdminAuthorOut(id=a.id, name=a.name, years=a.years) for a in found]


@router.post("/authors", response_model=AdminAuthorOut, status_code=status.HTTP_201_CREATED)
async def create_author(form: AuthorForm, current: AdminDep, session: SessionDep) -> AdminAuthorOut:
    author = await admin_catalog.create_author(session, actor=current.user, form=form)
    return AdminAuthorOut(id=author.id, name=author.name, years=author.years)


class AdminCategoryOut(BaseModel):
    id: int
    slug: str
    name: str
    emoji: str
    sort_order: int
    is_active: bool


@router.get("/categories", response_model=list[AdminCategoryOut])
async def list_categories(_: AdminDep, session: SessionDep) -> list[AdminCategoryOut]:
    return [
        AdminCategoryOut.model_validate(c, from_attributes=True)
        for c in await admin_catalog.list_categories(session)
    ]


@router.post("/categories", response_model=AdminCategoryOut, status_code=status.HTTP_201_CREATED)
async def create_category(
    form: CategoryForm, current: AdminDep, session: SessionDep
) -> AdminCategoryOut:
    category = await admin_catalog.save_category(session, actor=current.user, form=form)
    return AdminCategoryOut.model_validate(category, from_attributes=True)


@router.put("/categories/{category_id}", response_model=AdminCategoryOut)
async def update_category(
    category_id: int, form: CategoryForm, current: AdminDep, session: SessionDep
) -> AdminCategoryOut:
    try:
        category = await admin_catalog.save_category(
            session, actor=current.user, form=form, category_id=category_id
        )
    except InvalidInputError as exc:
        raise _fail(exc) from exc
    return AdminCategoryOut.model_validate(category, from_attributes=True)


# ───────────────────────────── Foydalanuvchilar ─────────────────────────────


class AdminUserRow(BaseModel):
    id: int
    telegram_id: int
    name: str
    username: str | None
    role: str
    coin_balance: int
    xp: int
    is_blocked: bool
    is_onboarded: bool
    created_at: datetime


class AdminUserPage(BaseModel):
    items: list[AdminUserRow]
    page: int
    pages: int
    total: int


class TransactionRow(BaseModel):
    amount: int
    reason: str
    description: str | None
    created_at: datetime


class AuditRow(BaseModel):
    id: int
    action: str
    actor: str | None = None
    target_type: str | None
    target_id: str | None
    meta: dict[str, Any]
    created_at: datetime


class AdminUserDetail(AdminUserRow):
    blocked_reason: str | None
    bot_blocked: bool
    books_finished: int
    transactions: list[TransactionRow]
    history: list[AuditRow]


def _user_row(user: User) -> AdminUserRow:
    return AdminUserRow(
        id=user.id, telegram_id=user.telegram_id, name=user.name,
        username=user.username, role=user.role, coin_balance=user.coin_balance, xp=user.xp,
        is_blocked=user.is_blocked, is_onboarded=user.is_onboarded, created_at=user.created_at,
    )  # fmt: skip


async def _detail(session: SessionDep, user_id: int) -> AdminUserDetail:
    detail = await admin_users.user_detail(session, user_id)
    if detail is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "user not found")
    return AdminUserDetail(
        **_user_row(detail.user).model_dump(),
        blocked_reason=detail.user.blocked_reason,
        bot_blocked=detail.user.bot_blocked_at is not None,
        books_finished=detail.books_finished,
        transactions=[
            TransactionRow(amount=t.amount, reason=t.reason, description=t.description, created_at=t.created_at)
            for t in detail.transactions
        ],
        history=[
            AuditRow(
                id=a.id, action=a.action, target_type=a.target_type, target_id=a.target_id,
                meta=a.meta, created_at=a.created_at,
            )
            for a in detail.audit
        ],
    )  # fmt: skip


@router.get("/users", response_model=AdminUserPage)
async def list_users(
    _: AdminDep,
    session: SessionDep,
    q: Annotated[str, Query(max_length=64)] = "",
    page: Page = 0,
) -> AdminUserPage:
    result = await admin_users.search_users(session, query=q, page=page)
    return AdminUserPage(
        items=[_user_row(u) for u in result.items], page=result.page, pages=result.pages,
        total=result.total,
    )  # fmt: skip


@router.get("/users/{user_id}", response_model=AdminUserDetail)
async def get_user(user_id: int, _: AdminDep, session: SessionDep) -> AdminUserDetail:
    return await _detail(session, user_id)


class BlockIn(BaseModel):
    reason: Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=500)]


@router.post("/users/{user_id}/block", response_model=AdminUserDetail)
async def block_user(
    user_id: int, body: BlockIn, current: AdminDep, session: SessionDep
) -> AdminUserDetail:
    try:
        await admin_users.set_blocked(
            session, actor=current.user, user_id=user_id, blocked=True, reason=body.reason
        )
    except InvalidInputError as exc:
        raise _fail(exc) from exc
    return await _detail(session, user_id)


@router.post("/users/{user_id}/unblock", response_model=AdminUserDetail)
async def unblock_user(user_id: int, current: AdminDep, session: SessionDep) -> AdminUserDetail:
    try:
        await admin_users.set_blocked(session, actor=current.user, user_id=user_id, blocked=False)
    except InvalidInputError as exc:
        raise _fail(exc) from exc
    return await _detail(session, user_id)


class RoleIn(BaseModel):
    role: Literal["user", "moderator", "admin"]


@router.put("/users/{user_id}/role", response_model=AdminUserDetail)
async def set_role(
    user_id: int, body: RoleIn, current: AdminDep, session: SessionDep
) -> AdminUserDetail:
    try:
        await admin_users.set_role(
            session, actor=current.user, user_id=user_id, role=UserRole(body.role)
        )
    except InvalidInputError as exc:
        raise _fail(exc) from exc
    return await _detail(session, user_id)


class CoinsIn(BaseModel):
    amount: int = Field(ge=-ADMIN_MAX_ADJUSTMENT, le=ADMIN_MAX_ADJUSTMENT)
    note: Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=255)]


@router.post("/users/{user_id}/coins", response_model=AdminUserDetail)
async def adjust_coins(
    user_id: int,
    body: CoinsIn,
    current: AdminDep,
    session: SessionDep,
    idempotency_key: Annotated[str, Header(min_length=8, max_length=64)],
) -> AdminUserDetail:
    """`Idempotency-Key` majburiy: tugma ikki marta bosilsa ham tanga bir marta o‘zgaradi."""
    if body.amount == 0:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "amount must not be zero")
    if await session.get(User, user_id) is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "user not found")
    try:
        await coins.admin_adjust(
            session, actor=current.user, user_id=user_id, amount=body.amount, note=body.note,
            request_id=idempotency_key,
        )  # fmt: skip
    except InsufficientCoinsError as exc:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT, "balance would be negative"
        ) from exc
    except InvalidInputError as exc:
        raise _fail(exc) from exc
    return await _detail(session, user_id)


# ───────────────────────────── Moderatsiya ─────────────────────────────


class ReportItemOut(BaseModel):
    review_id: int
    text: str
    rating: int | None
    status: str
    book: AuthorRefOut
    author: AuthorRefOut
    reports: int
    reasons: list[str]


class ReportsOut(BaseModel):
    open_total: int
    items: list[ReportItemOut]


@router.get("/reports", response_model=ReportsOut)
async def list_reports(_: ModeratorDep, session: SessionDep) -> ReportsOut:
    queue = await reviews.moderation_queue(session, limit=20)
    return ReportsOut(
        open_total=await reviews.open_reports_count(session),
        items=[
            ReportItemOut(
                review_id=item.review.id, text=item.review.text, rating=item.review.rating,
                status=item.review.status,
                book=AuthorRefOut(id=item.book.id, name=item.book.title),
                author=AuthorRefOut(id=item.author.id, name=item.author.name),
                reports=item.reports, reasons=list(item.reasons),
            )
            for item in queue
        ],
    )  # fmt: skip


class DecisionIn(BaseModel):
    decision: Literal["keep", "hide", "ban"]


@router.post("/reports/{review_id}", status_code=status.HTTP_204_NO_CONTENT)
async def moderate(
    review_id: int, body: DecisionIn, current: ModeratorDep, session: SessionDep
) -> None:
    try:
        await reviews.moderate(
            session, moderator=current.user, review_id=review_id, decision=body.decision
        )
    except InvalidInputError as exc:
        raise _fail(exc) from exc


# ───────────────────────────── Ommaviy xabarlar ─────────────────────────────


class BroadcastOut(BaseModel):
    id: int
    text: str
    status: str
    total: int
    sent: int
    failed: int
    created_at: datetime
    started_at: datetime | None
    finished_at: datetime | None


class BroadcastsOut(BaseModel):
    audience: int
    items: list[BroadcastOut]


class BroadcastIn(BaseModel):
    text: Annotated[
        str,
        StringConstraints(strip_whitespace=True, min_length=1, max_length=broadcasts.MAX_LENGTH),
    ]


def _broadcast(b: Broadcast) -> BroadcastOut:
    return BroadcastOut.model_validate(b, from_attributes=True)


@router.get("/broadcasts", response_model=BroadcastsOut)
async def list_broadcasts(_: AdminDep, session: SessionDep) -> BroadcastsOut:
    return BroadcastsOut(
        audience=await broadcasts.audience_size(session),
        items=[_broadcast(b) for b in await broadcasts.recent(session)],
    )


@router.post("/broadcasts", response_model=BroadcastOut, status_code=status.HTTP_201_CREATED)
async def create_broadcast(
    body: BroadcastIn, current: AdminDep, session: SessionDep
) -> BroadcastOut:
    try:
        return _broadcast(await broadcasts.create(session, actor=current.user, text=body.text))
    except InvalidInputError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, str(exc)) from exc


@router.post("/broadcasts/{broadcast_id}/cancel", response_model=BroadcastOut)
async def cancel_broadcast(
    broadcast_id: int, current: AdminDep, session: SessionDep
) -> BroadcastOut:
    try:
        return _broadcast(
            await broadcasts.cancel(session, actor=current.user, broadcast_id=broadcast_id)
        )
    except InvalidInputError as exc:
        raise _fail(exc) from exc


# ───────────────────────────── Hamjamiyat va viktorina ─────────────────────────────


class CreatedOut(BaseModel):
    id: int


@router.post("/clubs", response_model=CreatedOut, status_code=status.HTTP_201_CREATED)
async def create_club(form: ClubForm, current: AdminDep, session: SessionDep) -> CreatedOut:
    try:
        club = await admin_community.create_club(session, actor=current.user, form=form)
    except InvalidInputError as exc:
        raise _fail(exc) from exc
    return CreatedOut(id=club.id)


@router.post("/marathons", response_model=CreatedOut, status_code=status.HTTP_201_CREATED)
async def create_marathon(form: MarathonForm, current: AdminDep, session: SessionDep) -> CreatedOut:
    try:
        marathon = await admin_community.create_marathon(session, actor=current.user, form=form)
    except InvalidInputError as exc:
        raise _fail(exc) from exc
    return CreatedOut(id=marathon.id)


class QuizQuestionOut(BaseModel):
    id: int
    topic: str
    question: str
    options: list[str]
    correct_index: int
    explanation: str | None
    is_active: bool


class QuizPage(BaseModel):
    items: list[QuizQuestionOut]
    page: int
    pages: int
    total: int


@router.get("/quiz", response_model=QuizPage)
async def list_quiz(_: AdminDep, session: SessionDep, page: Page = 0) -> QuizPage:
    result = await admin_community.list_questions(session, page=page)
    return QuizPage(
        items=[QuizQuestionOut.model_validate(q, from_attributes=True) for q in result.items],
        page=result.page, pages=result.pages, total=result.total,
    )  # fmt: skip


@router.post("/quiz", response_model=QuizQuestionOut, status_code=status.HTTP_201_CREATED)
async def create_quiz(form: QuizForm, current: AdminDep, session: SessionDep) -> QuizQuestionOut:
    question = await admin_community.create_question(session, actor=current.user, form=form)
    return QuizQuestionOut.model_validate(question, from_attributes=True)


class ActiveIn(BaseModel):
    is_active: bool


@router.patch("/quiz/{question_id}", response_model=QuizQuestionOut)
async def toggle_quiz(
    question_id: int, body: ActiveIn, current: AdminDep, session: SessionDep
) -> QuizQuestionOut:
    try:
        question = await admin_community.set_question_active(
            session, actor=current.user, question_id=question_id, active=body.is_active
        )
    except InvalidInputError as exc:
        raise _fail(exc) from exc
    return QuizQuestionOut.model_validate(question, from_attributes=True)


# ───────────────────────────── Audit ─────────────────────────────


class AuditPage(BaseModel):
    items: list[AuditRow]
    page: int
    pages: int
    total: int


@router.get("/audit", response_model=AuditPage)
async def read_audit(_: AdminDep, session: SessionDep, page: Page = 0) -> AuditPage:
    result = await admin_users.audit_page(session, page=page)
    return AuditPage(
        items=[
            AuditRow(
                id=log.id, action=log.action, actor=name, target_type=log.target_type,
                target_id=log.target_id, meta=log.meta, created_at=log.created_at,
            )
            for log, name in result.items
        ],
        page=result.page, pages=result.pages, total=result.total,
    )  # fmt: skip
