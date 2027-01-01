
from datetime import datetime, timezone

from sqlalchemy import (
    Column,
    Integer,
    String,
    Boolean,
    DateTime,
    ForeignKey,
    Float,
    UniqueConstraint,
)

from app.database import Base


def current_time():
    return datetime.now(timezone.utc)


# Пользователи
class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    first_name = Column(String(100), nullable=False)
    last_name = Column(String(100), nullable=True)
    email = Column(String(255), unique=True, index=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    email_verified = Column(Boolean, default=False, nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), default=current_time)


# Подтверждение электронной почты
class EmailVerificationToken(Base):
    __tablename__ = "email_verification_tokens"

    id = Column(Integer, primary_key=True)
    user_id = Column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False
    )
    token_hash = Column(String(255), unique=True, nullable=False)
    expires_at = Column(DateTime(timezone=True), nullable=False)
    used_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=current_time)


# Доверенные устройства
class TrustedDevice(Base):
    __tablename__ = "trusted_devices"

    id = Column(Integer, primary_key=True)
    user_id = Column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False
    )
    device_name = Column(String(255), nullable=True)
    token_hash = Column(String(255), unique=True, nullable=False)
    created_at = Column(DateTime(timezone=True), default=current_time)
    last_used_at = Column(DateTime(timezone=True), nullable=True)
    expires_at = Column(DateTime(timezone=True), nullable=False)
    revoked_at = Column(DateTime(timezone=True), nullable=True)


# Сеансы входа
class UserSession(Base):
    __tablename__ = "user_sessions"

    id = Column(Integer, primary_key=True)
    user_id = Column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False
    )
    device_id = Column(
        Integer,
        ForeignKey("trusted_devices.id", ondelete="SET NULL"),
        nullable=True
    )
    token_hash = Column(String(255), unique=True, nullable=False)
    created_at = Column(DateTime(timezone=True), default=current_time)
    expires_at = Column(DateTime(timezone=True), nullable=False)
    revoked_at = Column(DateTime(timezone=True), nullable=True)


# Подписки пользователей
class Subscription(Base):
    __tablename__ = "subscriptions"

    id = Column(Integer, primary_key=True)
    user_id = Column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    plan_code = Column(String(20), nullable=False)
    plan_name = Column(String(50), nullable=False)
    price = Column(Integer, nullable=False)
    daily_limit = Column(Integer, nullable=False)

    status = Column(String(20), default="active", nullable=False)
    starts_at = Column(DateTime(timezone=True), nullable=False)
    expires_at = Column(DateTime(timezone=True), nullable=False)

    created_at = Column(DateTime(timezone=True), default=current_time)


# Заявки на оплату
class PaymentRequest(Base):
    __tablename__ = "payment_requests"

    id = Column(Integer, primary_key=True)
    user_id = Column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    plan_code = Column(String(20), nullable=False)
    plan_name = Column(String(50), nullable=False)
    amount = Column(Integer, nullable=False)

    status = Column(String(20), default="pending", nullable=False)
    created_at = Column(DateTime(timezone=True), default=current_time)
    reviewed_at = Column(DateTime(timezone=True), nullable=True)
    reviewed_by = Column(Integer, ForeignKey("users.id"), nullable=True)


# Настройки фильтров пользователей
class UserFilterSettings(Base):
    __tablename__ = "user_filter_settings"

    id = Column(Integer, primary_key=True)

    user_id = Column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
        index=True
    )

    visual_enabled = Column(Boolean, default=True, nullable=False)
    visual_max = Column(Integer, default=5, nullable=False)

    reviews_enabled = Column(Boolean, default=False, nullable=False)
    reviews_max = Column(Integer, default=5000, nullable=False)

    photos_enabled = Column(Boolean, default=False, nullable=False)
    photos_max = Column(Integer, default=10, nullable=False)

    rating_enabled = Column(Boolean, default=False, nullable=False)
    rating_max = Column(Float, default=4.0, nullable=False)

    updated_at = Column(
        DateTime(timezone=True),
        default=current_time,
        nullable=False
    )

# Привязка внешних аккаунтов (Google)
class OAuthAccount(Base):
    __tablename__ = "oauth_accounts"

    id = Column(Integer, primary_key=True)

    user_id = Column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    provider = Column(String(30), nullable=False)
    provider_user_id = Column(String(255), nullable=False)

    created_at = Column(
        DateTime(timezone=True),
        default=current_time,
        nullable=False
    )

    __table_args__ = (
        UniqueConstraint(
            "provider",
            "provider_user_id",
            name="uq_oauth_provider_user"
        ),
        UniqueConstraint(
            "user_id",
            "provider",
            name="uq_oauth_user_provider"
        ),
    )