from datetime import datetime, timedelta, timezone
from html import escape
import secrets
from urllib.parse import urlencode

import requests
from google.oauth2 import id_token
from google.auth.transport.requests import Request as GoogleRequest

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Response,
    Request,
)
from fastapi.responses import HTMLResponse, RedirectResponse
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy.orm import Session
from sqlalchemy import select

from app.database import SessionLocal
from app.models import (
    User,
    UserSession,
    EmailVerificationToken,
    OAuthAccount,
)
from app.security import (
    hash_password,
    verify_password,
    generate_token,
    hash_token,
)
from app.config import (
    APP_BASE_URL,
    COOKIE_SECURE,
    DASHBOARD_URL,
    ADMIN_EMAIL,
    GOOGLE_CLIENT_ID,
    GOOGLE_CLIENT_SECRET,
    YANDEX_CLIENT_ID,
    YANDEX_CLIENT_SECRET,
)
from app.email_service import send_verification_email


router = APIRouter(prefix="/api/auth", tags=["Authentication"])

SESSION_COOKIE = "teola_session"
SESSION_DAYS = 30
VERIFICATION_HOURS = 24


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


class RegisterRequest(BaseModel):
    first_name: str = Field(min_length=1, max_length=100)
    last_name: str | None = Field(default=None, max_length=100)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class ResendVerificationRequest(BaseModel):
    email: EmailStr


def create_verification_token(db: Session, user: User):
    now = datetime.now(timezone.utc)

    old_tokens = db.scalars(
        select(EmailVerificationToken).where(
            EmailVerificationToken.user_id == user.id,
            EmailVerificationToken.used_at.is_(None)
        )
    ).all()

    for old_token in old_tokens:
        old_token.used_at = now

    raw_token = generate_token()

    verification_token = EmailVerificationToken(
        user_id=user.id,
        token_hash=hash_token(raw_token),
        expires_at=now + timedelta(hours=VERIFICATION_HOURS)
    )

    db.add(verification_token)
    db.commit()

    verification_url = (
        f"{APP_BASE_URL}/api/auth/verify-email?token={raw_token}"
    )

    return verification_url


def send_user_verification_email(user: User, verification_url: str):
    return send_verification_email(
        to_email=user.email,
        first_name=user.first_name,
        verification_url=verification_url
    )


def get_current_user(
    request: Request,
    db: Session = Depends(get_db)
):
    raw_token = request.cookies.get(SESSION_COOKIE)

    if not raw_token:
        raise HTTPException(
            status_code=401,
            detail="Необходимо войти в аккаунт"
        )

    token_hash = hash_token(raw_token)

    user_session = db.scalar(
        select(UserSession).where(
            UserSession.token_hash == token_hash,
            UserSession.revoked_at.is_(None),
            UserSession.expires_at > datetime.now(timezone.utc)
        )
    )

    if not user_session:
        raise HTTPException(
            status_code=401,
            detail="Сессия завершена. Войди снова"
        )

    user = db.get(User, user_session.user_id)

    if not user or not user.is_active:
        raise HTTPException(
            status_code=401,
            detail="Аккаунт недоступен"
        )

    return user


# =========================================================
# GOOGLE OAUTH
# =========================================================

GOOGLE_REDIRECT_URI = f"{APP_BASE_URL}/api/auth/google/callback"


@router.get("/google")
def google_login():
    if not GOOGLE_CLIENT_ID or not GOOGLE_CLIENT_SECRET:
        raise HTTPException(
            status_code=500,
            detail="Google OAuth не настроен."
        )

    state = secrets.token_urlsafe(32)

    params = {
        "client_id": GOOGLE_CLIENT_ID,
        "redirect_uri": GOOGLE_REDIRECT_URI,
        "response_type": "code",
        "scope": "openid email profile",
        "state": state,
        "prompt": "select_account",
    }

    response = RedirectResponse(
        "https://accounts.google.com/o/oauth2/v2/auth?"
        + urlencode(params)
    )

    response.set_cookie(
        key="google_oauth_state",
        value=state,
        httponly=True,
        secure=COOKIE_SECURE,
        samesite="lax",
        max_age=600,
        path="/api/auth"
    )

    return response


@router.get("/google/callback")
def google_callback(
    request: Request,
    code: str | None = None,
    state: str | None = None,
    error: str | None = None,
    db: Session = Depends(get_db)
):
    def finish_redirect(path: str):
        response = RedirectResponse(
            url=f"{DASHBOARD_URL}{path}",
            status_code=303
        )
        response.delete_cookie(
            key="google_oauth_state",
            path="/api/auth"
        )
        return response

    if error or not code or not state:
        return finish_redirect("/?google_error=cancelled")

    saved_state = request.cookies.get("google_oauth_state")

    if not saved_state or not secrets.compare_digest(
        saved_state,
        state
    ):
        return finish_redirect("/?google_error=invalid_state")

    try:
        token_response = requests.post(
            "https://oauth2.googleapis.com/token",
            data={
                "code": code,
                "client_id": GOOGLE_CLIENT_ID,
                "client_secret": GOOGLE_CLIENT_SECRET,
                "redirect_uri": GOOGLE_REDIRECT_URI,
                "grant_type": "authorization_code",
            },
            timeout=15
        )

        token_response.raise_for_status()

        token_data = token_response.json()
        raw_id_token = token_data.get("id_token")

        if not raw_id_token:
            return finish_redirect("/?google_error=invalid_token")

        google_user = id_token.verify_oauth2_token(
            raw_id_token,
            GoogleRequest(),
            GOOGLE_CLIENT_ID,
            clock_skew_in_seconds=10
        )

    except Exception as exc:
        print("GOOGLE OAUTH ERROR:", repr(exc))
        return finish_redirect("/?google_error=verification_failed")

    email = google_user.get("email", "").strip().lower()
    google_id = google_user.get("sub")
    email_verified = google_user.get("email_verified") is True

    if not email or not google_id or not email_verified:
        return finish_redirect("/?google_error=email_not_verified")

    oauth_account = db.scalar(
        select(OAuthAccount).where(
            OAuthAccount.provider == "google",
            OAuthAccount.provider_user_id == google_id
        )
    )

    if oauth_account:
        user = db.get(User, oauth_account.user_id)

    else:
        user = db.scalar(
            select(User).where(User.email == email)
        )

        if user:
            if not user.email_verified or not user.is_active:
                return finish_redirect("/?google_error=email_conflict")

        else:
            full_name = google_user.get("name", "").strip()

            first_name = (
                google_user.get("given_name", "").strip()
                or full_name
                or email.split("@")[0]
            )

            last_name = (
                google_user.get("family_name", "").strip()
                or None
            )

            user = User(
                first_name=first_name[:100],
                last_name=last_name[:100] if last_name else None,
                email=email,
                password_hash=hash_password(generate_token()),
                email_verified=True,
                is_active=True
            )

            db.add(user)
            db.flush()

        db.add(
            OAuthAccount(
                user_id=user.id,
                provider="google",
                provider_user_id=google_id
            )
        )

    if not user or not user.is_active:
        db.rollback()
        return finish_redirect("/?google_error=account_unavailable")

    raw_session_token = generate_token()

    db.add(
        UserSession(
            user_id=user.id,
            token_hash=hash_token(raw_session_token),
            expires_at=datetime.now(timezone.utc)
            + timedelta(days=SESSION_DAYS)
        )
    )

    try:
        db.commit()
    except Exception as exc:
        print("GOOGLE ACCOUNT COMMIT ERROR:", repr(exc))
        db.rollback()
        return finish_redirect("/?google_error=account_error")

    response = RedirectResponse(
        url=DASHBOARD_URL,
        status_code=303
    )

    response.set_cookie(
        key=SESSION_COOKIE,
        value=raw_session_token,
        httponly=True,
        secure=COOKIE_SECURE,
        samesite="lax",
        max_age=SESSION_DAYS * 24 * 60 * 60,
        path="/"
    )

    response.delete_cookie(
        key="google_oauth_state",
        path="/api/auth"
    )

    return response


# =========================================================
# YANDEX OAUTH
# =========================================================

YANDEX_REDIRECT_URI = f"{APP_BASE_URL}/api/auth/yandex/callback"


@router.get("/yandex")
def yandex_login():
    if not YANDEX_CLIENT_ID:
        return RedirectResponse("/?yandex_error=config")

    state = secrets.token_urlsafe(32)

    params = {
        "response_type": "code",
        "client_id": YANDEX_CLIENT_ID,
        "redirect_uri": YANDEX_REDIRECT_URI,
        "scope": "login:email login:info",
        "state": state,
    }

    response = RedirectResponse(
        "https://oauth.yandex.ru/authorize?" + urlencode(params),
        status_code=302,
    )

    response.set_cookie(
        key="yandex_oauth_state",
        value=state,
        httponly=True,
        secure=COOKIE_SECURE,
        samesite="lax",
        max_age=600,
        path="/api/auth",
    )

    return response


@router.get("/yandex/callback")
def yandex_callback(
    request: Request,
    code: str = None,
    state: str = None,
    error: str = None,
    db: Session = Depends(get_db),
):
    def finish_redirect(error_code):
        response = RedirectResponse(
            url=f"{DASHBOARD_URL}/?yandex_error={error_code}",
            status_code=303,
        )
        response.delete_cookie(
            "yandex_oauth_state",
            path="/api/auth",
        )
        return response

    if error:
        return finish_redirect("cancelled")

    saved_state = request.cookies.get("yandex_oauth_state")

    if not state or not saved_state or not secrets.compare_digest(
        state, saved_state
    ):
        return finish_redirect("state")

    if not code or not YANDEX_CLIENT_SECRET:
        return finish_redirect("config")

    try:
        token_response = requests.post(
            "https://oauth.yandex.ru/token",
            data={
                "grant_type": "authorization_code",
                "code": code,
                "client_id": YANDEX_CLIENT_ID,
                "client_secret": YANDEX_CLIENT_SECRET,
                "redirect_uri": YANDEX_REDIRECT_URI,
            },
            timeout=15,
        )

        token_response.raise_for_status()
        access_token = token_response.json().get("access_token")

        if not access_token:
            return finish_redirect("token")

        profile_response = requests.get(
            "https://login.yandex.ru/info?format=json",
            headers={"Authorization": f"OAuth {access_token}"},
            timeout=15,
        )

        profile_response.raise_for_status()
        profile = profile_response.json()

        yandex_id = str(profile.get("id") or "")
        email = (profile.get("default_email") or "").strip().lower()

        if not yandex_id or not email:
            return finish_redirect("profile")

        oauth_account = db.scalar(
            select(OAuthAccount).where(
                OAuthAccount.provider == "yandex",
                OAuthAccount.provider_user_id == yandex_id,
            )
        )

        if oauth_account:
            user = db.get(User, oauth_account.user_id)

        else:
            user = db.scalar(
                select(User).where(User.email == email)
            )

            if user:
                if not user.email_verified or not user.is_active:
                    return finish_redirect("email_conflict")

            else:
                first_name = (
                    profile.get("first_name")
                    or profile.get("login")
                    or email.split("@")[0]
                )[:100]

                last_name = profile.get("last_name") or None

                user = User(
                    first_name=first_name,
                    last_name=last_name,
                    email=email,
                    password_hash=hash_password(generate_token()),
                    email_verified=True,
                    is_active=True,
                )

                db.add(user)
                db.flush()

            db.add(
                OAuthAccount(
                    provider="yandex",
                    provider_user_id=yandex_id,
                    user_id=user.id,
                )
            )

        if not user or not user.is_active:
            return finish_redirect("account_unavailable")

        raw_session_token = generate_token()

        db.add(
            UserSession(
                user_id=user.id,
                token_hash=hash_token(raw_session_token),
                expires_at=datetime.now(timezone.utc)
                + timedelta(days=SESSION_DAYS),
            )
        )

        db.commit()

        response = RedirectResponse(
            url=DASHBOARD_URL,
            status_code=303,
        )

        response.set_cookie(
            key=SESSION_COOKIE,
            value=raw_session_token,
            httponly=True,
            secure=COOKIE_SECURE,
            samesite="lax",
            max_age=SESSION_DAYS * 24 * 60 * 60,
            path="/",
        )

        response.delete_cookie(
            "yandex_oauth_state",
            path="/api/auth",
        )

        return response

    except Exception as exc:
        print("YANDEX OAUTH ERROR:", repr(exc))
        db.rollback()
        return finish_redirect("account_error")


# =========================================================
# REGISTRATION
# =========================================================

@router.post("/register")
def register(
    data: RegisterRequest,
    db: Session = Depends(get_db)
):
    email = data.email.strip().lower()

    existing_user = db.scalar(
        select(User).where(User.email == email)
    )

    if existing_user:
        raise HTTPException(
            status_code=409,
            detail=(
                "Аккаунт с такой почтой уже существует. "
                "Если почта ещё не подтверждена, "
                "запроси новое письмо."
            )
        )

    user = User(
        first_name=data.first_name.strip(),
        last_name=data.last_name.strip() if data.last_name else None,
        email=email,
        password_hash=hash_password(data.password),
        email_verified=False,
        is_active=True
    )

    db.add(user)
    db.commit()
    db.refresh(user)

    verification_url = create_verification_token(db, user)

    try:
        send_user_verification_email(user, verification_url)

    except Exception as exc:
        print("EMAIL SEND ERROR:", repr(exc))

        raise HTTPException(
            status_code=503,
            detail=(
                "Аккаунт создан, но письмо отправить не удалось. "
                "Попробуй запросить письмо повторно."
            )
        )

    return {
        "success": True,
        "message": (
            "Аккаунт создан. Проверь почту и перейди "
            "по ссылке для подтверждения."
        ),
        "user": {
            "id": user.id,
            "first_name": user.first_name,
            "last_name": user.last_name,
            "email": user.email,
            "email_verified": user.email_verified
        },
        "email_delivery": "sent"
    }


# =========================================================
# RESEND VERIFICATION EMAIL
# =========================================================

@router.post("/resend-verification")
def resend_verification(
    data: ResendVerificationRequest,
    db: Session = Depends(get_db)
):
    email = data.email.strip().lower()

    user = db.scalar(
        select(User).where(User.email == email)
    )

    if not user or user.email_verified or not user.is_active:
        return {
            "success": True,
            "message": (
                "Если аккаунт существует и почта ещё не "
                "подтверждена, письмо будет отправлено."
            )
        }

    verification_url = create_verification_token(db, user)

    try:
        send_user_verification_email(user, verification_url)

    except Exception as exc:
        print("EMAIL RESEND ERROR:", repr(exc))

        raise HTTPException(
            status_code=503,
            detail="Не удалось отправить письмо. Попробуй позже."
        )

    return {
        "success": True,
        "message": "Письмо для подтверждения отправлено."
    }


# =========================================================
# EMAIL VERIFICATION
# =========================================================

@router.get("/verify-email", response_class=HTMLResponse)
def verify_email(
    token: str,
    db: Session = Depends(get_db)
):
    token_hash = hash_token(token)
    now = datetime.now(timezone.utc)

    verification_token = db.scalar(
        select(EmailVerificationToken).where(
            EmailVerificationToken.token_hash == token_hash,
            EmailVerificationToken.used_at.is_(None),
            EmailVerificationToken.expires_at > now
        )
    )

    if not verification_token:
        return HTMLResponse(
            content="""
                <html>
                    <head>
                        <meta charset="UTF-8">
                        <title>Teola Outreach</title>
                    </head>
                    <body style="font-family:Arial,sans-serif;
                    background:#111;color:#fff;display:flex;
                    justify-content:center;align-items:center;
                    min-height:90vh;">
                        <div style="text-align:center;
                        max-width:500px;padding:30px;">
                            <h2>Ссылка недействительна</h2>
                            <p>
                                Возможно, срок действия ссылки истёк
                                или она уже использована.
                                Запроси новое письмо для подтверждения.
                            </p>
                        </div>
                    </body>
                </html>
            """,
            status_code=400
        )

    user = db.get(User, verification_token.user_id)

    if not user or not user.is_active:
        return HTMLResponse(
            content="<h2>Аккаунт недоступен</h2>",
            status_code=400
        )

    user.email_verified = True
    verification_token.used_at = now

    db.commit()

    return HTMLResponse(
        content="""
            <!DOCTYPE html>
            <html lang="ru">
                <head>
                    <meta charset="UTF-8">
                    <meta name="viewport"
                          content="width=device-width, initial-scale=1.0">
                    <title>Почта подтверждена — Teola Outreach</title>
                </head>
                <body style="margin:0;background:#111;color:#fff;
                font-family:Arial,sans-serif;display:flex;
                justify-content:center;align-items:center;
                min-height:100vh;">
                    <div style="text-align:center;
                    max-width:500px;padding:30px;">
                        <h1 style="color:#d69a45;">
                            Почта подтверждена!
                        </h1>
                        <p>Регистрация в Teola Outreach завершена.</p>
                        <p>
                            Теперь ты можешь вернуться в приложение
                            и войти в аккаунт.
                        </p>
                    </div>
                </body>
            </html>
        """
    )


# =========================================================
# LOGIN
# =========================================================

@router.post("/login")
def login(
    data: LoginRequest,
    response: Response,
    db: Session = Depends(get_db)
):
    email = data.email.strip().lower()

    user = db.scalar(
        select(User).where(User.email == email)
    )

    if not user or not verify_password(
        data.password,
        user.password_hash
    ):
        raise HTTPException(
            status_code=401,
            detail="Неверная почта или пароль"
        )

    if not user.is_active:
        raise HTTPException(
            status_code=403,
            detail="Аккаунт заблокирован"
        )

    if not user.email_verified:
        raise HTTPException(
            status_code=403,
            detail="Сначала подтверди почту"
        )

    raw_token = generate_token()

    expires_at = (
        datetime.now(timezone.utc)
        + timedelta(days=SESSION_DAYS)
    )

    user_session = UserSession(
        user_id=user.id,
        token_hash=hash_token(raw_token),
        expires_at=expires_at
    )

    db.add(user_session)
    db.commit()

    response.set_cookie(
        key=SESSION_COOKIE,
        value=raw_token,
        httponly=True,
        secure=COOKIE_SECURE,
        samesite="lax",
        max_age=SESSION_DAYS * 24 * 60 * 60,
        path="/"
    )

    return {
        "success": True,
        "message": "Вход выполнен",
        "user": {
            "id": user.id,
            "first_name": user.first_name,
            "last_name": user.last_name,
            "email": user.email
        }
    }


# =========================================================
# LOGOUT
# =========================================================

@router.post("/logout")
def logout(
    request: Request,
    response: Response,
    db: Session = Depends(get_db)
):
    raw_token = request.cookies.get(SESSION_COOKIE)

    if raw_token:
        token_hash = hash_token(raw_token)

        user_session = db.scalar(
            select(UserSession).where(
                UserSession.token_hash == token_hash,
                UserSession.revoked_at.is_(None)
            )
        )

        if user_session:
            user_session.revoked_at = datetime.now(timezone.utc)
            db.commit()

    response.delete_cookie(
        key=SESSION_COOKIE,
        path="/",
        httponly=True,
        samesite="lax"
    )

    return {
        "success": True,
        "message": "Выход выполнен"
    }


# =========================================================
# CURRENT USER
# =========================================================

@router.get("/me")
def get_me(user: User = Depends(get_current_user)):
    return {
        "authenticated": True,
        "user": {
            "id": user.id,
            "first_name": user.first_name,
            "last_name": user.last_name,
            "email": user.email,
            "email_verified": user.email_verified,
            "created_at": user.created_at
        }
    }


# =========================================================
# PROFILE UPDATE
# =========================================================

class ProfileUpdateRequest(BaseModel):
    first_name: str = Field(min_length=1, max_length=100)
    last_name: str | None = Field(default=None, max_length=100)


@router.patch("/profile")
def update_profile(
    data: ProfileUpdateRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    first_name = data.first_name.strip()
    last_name = data.last_name.strip() if data.last_name else None

    if not first_name:
        raise HTTPException(
            status_code=400,
            detail="Имя не может быть пустым."
        )

    if len(first_name) > 100 or (
        last_name is not None and len(last_name) > 100
    ):
        raise HTTPException(
            status_code=400,
            detail="Имя и фамилия не должны превышать 100 символов."
        )

    user.first_name = first_name
    user.last_name = last_name

    db.commit()
    db.refresh(user)

    return {
        "success": True,
        "user": {
            "id": user.id,
            "first_name": user.first_name,
            "last_name": user.last_name,
            "email": user.email,
            "email_verified": user.email_verified,
            "created_at": user.created_at
        }
    }


# =========================================================
# GMAIL CONNECTION FOR EMAIL SENDING
# =========================================================

GMAIL_REDIRECT_URI = f"{APP_BASE_URL}/api/auth/gmail/callback"


@router.get("/gmail/connect")
def gmail_connect(
    user: User = Depends(get_current_user)
):
    if not ADMIN_EMAIL or user.email.lower() != ADMIN_EMAIL.lower():
        raise HTTPException(
            status_code=403,
            detail="Нет доступа к настройке Gmail."
        )

    if not GOOGLE_CLIENT_ID or not GOOGLE_CLIENT_SECRET:
        raise HTTPException(
            status_code=500,
            detail="Google OAuth не настроен."
        )

    state = secrets.token_urlsafe(32)

    params = {
        "client_id": GOOGLE_CLIENT_ID,
        "redirect_uri": GMAIL_REDIRECT_URI,
        "response_type": "code",
        "scope": "https://www.googleapis.com/auth/gmail.send",
        "access_type": "offline",
        "prompt": "consent",
        "state": state,
    }

    response = RedirectResponse(
        "https://accounts.google.com/o/oauth2/v2/auth?"
        + urlencode(params)
    )

    response.set_cookie(
        key="gmail_oauth_state",
        value=state,
        httponly=True,
        secure=COOKIE_SECURE,
        samesite="lax",
        max_age=600,
        path="/api/auth/gmail"
    )

    return response


@router.get("/gmail/callback", response_class=HTMLResponse)
def gmail_callback(
    request: Request,
    code: str | None = None,
    state: str | None = None,
    error: str | None = None,
    user: User = Depends(get_current_user)
):
    if not ADMIN_EMAIL or user.email.lower() != ADMIN_EMAIL.lower():
        raise HTTPException(
            status_code=403,
            detail="Нет доступа к настройке Gmail."
        )

    saved_state = request.cookies.get("gmail_oauth_state")

    if error or not code:
        raise HTTPException(
            status_code=400,
            detail="Подключение Gmail отменено."
        )

    if not saved_state or not state or not secrets.compare_digest(
        saved_state,
        state
    ):
        raise HTTPException(
            status_code=400,
            detail="Ошибка проверки Gmail OAuth."
        )

    try:
        token_response = requests.post(
            "https://oauth2.googleapis.com/token",
            data={
                "code": code,
                "client_id": GOOGLE_CLIENT_ID,
                "client_secret": GOOGLE_CLIENT_SECRET,
                "redirect_uri": GMAIL_REDIRECT_URI,
                "grant_type": "authorization_code",
            },
            timeout=20,
        )

        token_response.raise_for_status()
        token_data = token_response.json()

        refresh_token = token_data.get("refresh_token")

        if not refresh_token:
            raise RuntimeError(
                "Google не вернул refresh_token. "
                "Нужно повторно выдать разрешение."
            )

        safe_sender_email = escape(user.email, quote=True)
        safe_refresh_token = escape(refresh_token, quote=True)

    except Exception as exc:
        print("GMAIL OAUTH ERROR:", repr(exc))

        raise HTTPException(
            status_code=500,
            detail="Не удалось подключить Gmail. Проверь терминал."
        )

    response = HTMLResponse(
        f"""
        <!DOCTYPE html>
        <html lang="ru">
            <head>
                <meta charset="UTF-8">
                <meta name="viewport"
                      content="width=device-width, initial-scale=1.0">
                <title>Gmail подключён — Teola Outreach</title>
            </head>
            <body style="font-family:Arial,sans-serif;
                         background:#111;color:#fff;
                         padding:40px 20px;max-width:760px;margin:0 auto;">
                <h2 style="color:#d69a45;">Gmail подключён</h2>

                <p>
                    Скопируй значения ниже и вручную добавь их
                    в Environment Variables в настройках Render.
                    Не отправляй эти значения никому.
                </p>

                <label>GMAIL_SENDER_EMAIL</label>

                <textarea readonly
                    style="display:block;width:100%;box-sizing:border-box;
                    min-height:44px;margin:8px 0 20px;padding:12px;">{safe_sender_email}</textarea>

                <label>GMAIL_REFRESH_TOKEN</label>

                <textarea readonly
                    style="display:block;width:100%;box-sizing:border-box;
                    min-height:100px;margin:8px 0 20px;padding:12px;">{safe_refresh_token}</textarea>

                <p style="color:#d69a45;">
                    После добавления переменных сохрани настройки Render.
                    Токен не сохраняется автоматически в приложении.
                </p>
            </body>
        </html>
        """
    )

    response.delete_cookie(
        key="gmail_oauth_state",
        path="/api/auth/gmail"
    )

    return response