
from datetime import datetime, timezone
import calendar

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from app.auth import get_current_user, get_db
from app.config import ADMIN_EMAIL
from app.models import User, Subscription, PaymentRequest


router = APIRouter(
    prefix="/api/subscription",
    tags=["Subscriptions"]
)


PLANS = {
    "basic": {
        "name": "Basic",
        "price": 399,
        "daily_limit": 50
    },
    "standard": {
        "name": "Standard",
        "price": 849,
        "daily_limit": 100
    },
    "pro": {
        "name": "Pro",
        "price": 1490,
        "daily_limit": 200
    }
}


class CreatePaymentRequest(BaseModel):
    plan_code: str


def add_calendar_month(date):
    month = date.month + 1
    year = date.year

    if month > 12:
        month = 1
        year += 1

    day = min(date.day, calendar.monthrange(year, month)[1])

    return date.replace(year=year, month=month, day=day)


def require_admin(user):
    if not ADMIN_EMAIL or user.email.lower() != ADMIN_EMAIL.lower():
        raise HTTPException(
            status_code=403,
            detail="Нет доступа к управлению заявками."
        )


@router.get("/plans")
def get_plans():
    return PLANS


# Создание заявки на оплату
@router.post("/request")
def create_payment_request(
    data: CreatePaymentRequest,
    user: User = Depends(get_current_user),
    db=Depends(get_db)
):
    if not user.email_verified:
        raise HTTPException(
            status_code=403,
            detail="Сначала подтверди электронную почту."
        )

    plan_code = data.plan_code.lower()

    if plan_code not in PLANS:
        raise HTTPException(
            status_code=400,
            detail="Такого тарифа не существует."
        )

    existing = db.query(PaymentRequest).filter(
        PaymentRequest.user_id == user.id,
        PaymentRequest.status == "pending"
    ).first()

    if existing:
        raise HTTPException(
            status_code=409,
            detail="У тебя уже есть заявка, ожидающая проверки."
        )

    plan = PLANS[plan_code]

    payment_request = PaymentRequest(
        user_id=user.id,
        plan_code=plan_code,
        plan_name=plan["name"],
        amount=plan["price"],
        status="pending"
    )

    db.add(payment_request)
    db.commit()
    db.refresh(payment_request)

    return {
        "success": True,
        "request_id": payment_request.id,
        "plan": plan["name"],
        "amount": plan["price"],
        "status": payment_request.status,
        "message": "Заявка создана. Ожидай проверки оплаты."
    }


# Получение последней заявки пользователя
@router.get("/my-request")
def get_my_payment_request(
    user: User = Depends(get_current_user),
    db=Depends(get_db)
):
    payment_request = db.query(PaymentRequest).filter(
        PaymentRequest.user_id == user.id
    ).order_by(
        PaymentRequest.created_at.desc()
    ).first()

    if not payment_request:
        return {
            "exists": False,
            "message": "У тебя пока нет заявок на оплату."
        }

    return {
        "exists": True,
        "request_id": payment_request.id,
        "plan_code": payment_request.plan_code,
        "plan_name": payment_request.plan_name,
        "amount": payment_request.amount,
        "status": payment_request.status,
        "created_at": payment_request.created_at.isoformat(),
        "reviewed_at": (
            payment_request.reviewed_at.isoformat()
            if payment_request.reviewed_at else None
        )
    }


# Получение активной подписки
@router.get("/my")
def get_my_subscription(
    user: User = Depends(get_current_user),
    db=Depends(get_db)
):
    subscription = db.query(Subscription).filter(
        Subscription.user_id == user.id,
        Subscription.status == "active"
    ).order_by(
        Subscription.expires_at.desc()
    ).first()

    if not subscription:
        return {
            "active": False,
            "message": "Нет активного тарифа."
        }

    now = datetime.now(timezone.utc)
    expires_at = subscription.expires_at

    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)

    if expires_at <= now:
        subscription.status = "expired"
        db.commit()

        return {
            "active": False,
            "message": "Срок действия тарифа закончился."
        }

    return {
        "active": True,
        "plan_code": subscription.plan_code,
        "plan_name": subscription.plan_name,
        "price": subscription.price,
        "daily_limit": subscription.daily_limit,
        "starts_at": subscription.starts_at.isoformat(),
        "expires_at": subscription.expires_at.isoformat()
    }


# Получение заявок для администратора
@router.get("/admin/requests")
def get_payment_requests(
    user: User = Depends(get_current_user),
    db=Depends(get_db)
):
    require_admin(user)

    requests = db.query(PaymentRequest).filter(
        PaymentRequest.status == "pending"
    ).order_by(
        PaymentRequest.created_at.asc()
    ).all()

    return [
        {
            "id": item.id,
            "user_id": item.user_id,
            "user_email": db.query(User.email).filter(
                User.id == item.user_id
            ).scalar(),
            "plan_code": item.plan_code,
            "plan_name": item.plan_name,
            "amount": item.amount,
            "created_at": item.created_at.isoformat()
        }
        for item in requests
    ]


# Ручное подтверждение оплаты администратором
@router.post("/admin/requests/{request_id}/approve")
def approve_payment_request(
    request_id: int,
    user: User = Depends(get_current_user),
    db=Depends(get_db)
):
    require_admin(user)

    payment_request = db.query(PaymentRequest).filter(
        PaymentRequest.id == request_id,
        PaymentRequest.status == "pending"
    ).first()

    if not payment_request:
        raise HTTPException(
            status_code=404,
            detail="Заявка не найдена или уже обработана."
        )

    plan = PLANS.get(payment_request.plan_code)

    if not plan:
        raise HTTPException(
            status_code=400,
            detail="Тариф заявки больше не существует."
        )

    now = datetime.now(timezone.utc)
    expires_at = add_calendar_month(now)

    db.query(Subscription).filter(
        Subscription.user_id == payment_request.user_id,
        Subscription.status == "active"
    ).update(
        {"status": "replaced"},
        synchronize_session=False
    )

    subscription = Subscription(
        user_id=payment_request.user_id,
        plan_code=payment_request.plan_code,
        plan_name=plan["name"],
        price=plan["price"],
        daily_limit=plan["daily_limit"],
        status="active",
        starts_at=now,
        expires_at=expires_at
    )

    payment_request.status = "approved"
    payment_request.reviewed_at = now
    payment_request.reviewed_by = user.id

    db.add(subscription)
    db.commit()

    return {
        "success": True,
        "message": "Оплата подтверждена. Тариф подключён.",
        "user_id": payment_request.user_id,
        "plan": plan["name"],
        "expires_at": expires_at.isoformat()
    }


# Ручное отклонение заявки администратором
@router.post("/admin/requests/{request_id}/reject")
def reject_payment_request(
    request_id: int,
    user: User = Depends(get_current_user),
    db=Depends(get_db)
):
    require_admin(user)

    payment_request = db.query(PaymentRequest).filter(
        PaymentRequest.id == request_id,
        PaymentRequest.status == "pending"
    ).first()

    if not payment_request:
        raise HTTPException(
            status_code=404,
            detail="Заявка не найдена или уже обработана."
        )

    payment_request.status = "rejected"
    payment_request.reviewed_at = datetime.now(timezone.utc)
    payment_request.reviewed_by = user.id

    db.commit()

    return {
        "success": True,
        "message": "Заявка отклонена."
    }
