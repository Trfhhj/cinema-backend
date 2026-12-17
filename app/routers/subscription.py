
from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User, Subscription, Movie
from app.schemas import SubscriptionResponse, MovieResponse
from app.auth import get_current_user

router = APIRouter(prefix="/api/subscription", tags=["Подписка"])

# Цена подписки, рублей за месяц
SUBSCRIPTION_PRICE_RUB = 399.0


@router.get("", response_model=SubscriptionResponse)
def get_my_subscription(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    """Моя текущая подписка"""
    sub = db.query(Subscription).filter(
        Subscription.user_id == user.id,
        Subscription.is_active == True
    ).first()

    if not sub:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Активная подписка отсутствует"
        )

    # Автоистечение по сроку
    now = datetime.now(sub.expires_at.tzinfo)
    if sub.expires_at < now:
        sub.is_active = False
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Подписка истекла"
        )

    return sub


@router.post("", response_model=SubscriptionResponse, status_code=status.HTTP_201_CREATED)
def buy_subscription(
    plan: str = "monthly",
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    """Оформить подписку (ежемесячная, 399 руб.)"""
    if plan != "monthly":
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Доступен только план 'monthly'"
        )

    # Получаем все активные подписки пользователя
    existing_subscriptions = db.query(Subscription).filter(
        Subscription.user_id == user.id,
        Subscription.is_active == True
    ).all()

    has_valid_subscription = False

    # Проверяем срок действия каждой подписки
    for existing in existing_subscriptions:
        now = datetime.now(existing.expires_at.tzinfo)

        if existing.expires_at >= now:
            has_valid_subscription = True
        else:
            existing.is_active = False

    # Сохраняем изменения статусов истёкших подписок
    db.commit()

    if has_valid_subscription:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="У вас уже есть активная подписка"
        )

    # Создаём новую подписку
    sub = Subscription(
        user_id=user.id,
        plan=plan,
        expires_at=datetime.now() + timedelta(days=30)
    )

    db.add(sub)
    db.commit()
    db.refresh(sub)
    return sub


@router.delete("", status_code=status.HTTP_204_NO_CONTENT)
def cancel_subscription(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    """Отменить подписку"""
    sub = db.query(Subscription).filter(
        Subscription.user_id == user.id,
        Subscription.is_active == True
    ).first()

    if not sub:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Активная подписка отсутствует"
        )

    sub.is_active = False
    db.commit()
    return None


@router.post("/renew")
def renew_subscription(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    """Продлить подписку на 30 дней (истёкшую или отменённую — реактивировать)"""
    sub = db.query(Subscription).filter(
        Subscription.user_id == user.id
    ).order_by(Subscription.id.desc()).first()

    if not sub:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Подписка не найдена — сначала оформите её"
        )

    now = datetime.now(sub.expires_at.tzinfo)

    if sub.is_active and sub.expires_at >= now:
        sub.expires_at = sub.expires_at + timedelta(days=30)
        action = "продлена на 30 дней"
    else:
        sub.is_active = True
        sub.expires_at = datetime.now() + timedelta(days=30)
        action = "реактивирована на 30 дней"

    db.commit()
    db.refresh(sub)

    return {
        "message": f"Подписка {action}",
        "subscription": {
            "id": sub.id,
            "plan": sub.plan,
            "started_at": str(sub.started_at),
            "expires_at": str(sub.expires_at),
            "is_active": sub.is_active
        }
    }


@router.get("/catalog", response_model=list[MovieResponse])
def get_subscription_catalog(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    """Каталог фильмов, доступных по подписке (требуется активная подписка)"""
    sub = db.query(Subscription).filter(
        Subscription.user_id == user.id,
        Subscription.is_active == True
    ).first()

    if not sub:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Доступно только с активной подпиской"
        )

    # Проверяем срок действия подписки
    now = datetime.now(sub.expires_at.tzinfo)

    if sub.expires_at < now:
        sub.is_active = False
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Подписка истекла"
        )

    return db.query(Movie).filter(
        Movie.is_available_in_subscription == True
    ).all()
