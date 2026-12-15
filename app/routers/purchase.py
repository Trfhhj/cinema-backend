
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User, CartItem, License, Movie
from app.schemas import PurchaseItemsRequest
from app.auth import get_current_user

router = APIRouter(prefix="/api", tags=["Покупки"])


@router.post("/purchase", status_code=status.HTTP_201_CREATED)
def purchase_cart(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """Купить все фильмы из корзины"""
    items = db.query(CartItem).filter(CartItem.user_id == user.id).all()
    if not items:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Корзина пуста"
        )

    purchased = []

    for item in items:
        movie = db.query(Movie).filter(Movie.id == item.movie_id).first()

        if not movie:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Фильм с ID {item.movie_id} не найден"
            )

        if not movie.is_available_for_purchase:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Фильм «{movie.title}» недоступен для покупки"
            )

        already_owned = db.query(License).filter(
            License.user_id == user.id,
            License.movie_id == item.movie_id
        ).first()

        if already_owned:
            db.delete(item)
            continue

        license_ = License(
            user_id=user.id,
            movie_id=item.movie_id,
            price=movie.price,
            currency=movie.currency
        )

        db.add(license_)
        purchased.append(item.movie_id)
        db.delete(item)

    if not purchased:
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Все фильмы из корзины уже есть в вашей библиотеке"
        )

    db.commit()

    return {
        "message": "Покупка успешно завершена",
        "purchased_movie_ids": purchased,
        "total_count": len(purchased)
    }


@router.post("/purchase/items", status_code=status.HTTP_201_CREATED)
def purchase_selected_items(
    request: PurchaseItemsRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    """Купить выбранные фильмы из корзины (остальные остаются в корзине)"""
    requested_ids = set(request.movie_ids)

    cart_items = db.query(CartItem).filter(
        CartItem.user_id == user.id,
        CartItem.movie_id.in_(requested_ids)
    ).all()

    if not cart_items:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Выбранных фильмов нет в корзине"
        )

    purchased = []

    for item in cart_items:
        movie = db.query(Movie).filter(Movie.id == item.movie_id).first()

        if not movie:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Фильм с ID {item.movie_id} не найден"
            )

        if not movie.is_available_for_purchase:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Фильм «{movie.title}» недоступен для покупки"
            )

        already_owned = db.query(License).filter(
            License.user_id == user.id,
            License.movie_id == item.movie_id
        ).first()

        if already_owned:
            db.delete(item)
            continue

        license_ = License(
            user_id=user.id,
            movie_id=item.movie_id,
            price=movie.price,
            currency=movie.currency
        )

        db.add(license_)
        purchased.append(item.movie_id)
        db.delete(item)

    db.commit()

    remaining = db.query(CartItem).filter(
        CartItem.user_id == user.id
    ).all()

    return {
        "message": "Покупка выбранных фильмов завершена",
        "purchased_movie_ids": purchased,
        "total_count": len(purchased),
        "left_in_cart": [item.movie_id for item in remaining],
    }


@router.post("/movies/{movie_id}/buy", status_code=status.HTTP_201_CREATED)
def buy_movie_directly(
    movie_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    """Быстрая покупка фильма в один клик, минуя корзину"""
    movie = db.query(Movie).filter(Movie.id == movie_id).first()

    if not movie:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Фильм не найден"
        )

    if not movie.is_available_for_purchase:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Фильм недоступен для покупки"
        )

    already_owned = db.query(License).filter(
        License.user_id == user.id,
        License.movie_id == movie_id
    ).first()

    if already_owned:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Фильм уже есть в вашей библиотеке"
        )

    license_ = License(
        user_id=user.id,
        movie_id=movie_id,
        price=movie.price,
        currency=movie.currency
    )

    db.add(license_)

    cart_item = db.query(CartItem).filter(
        CartItem.user_id == user.id,
        CartItem.movie_id == movie_id
    ).first()

    if cart_item:
        db.delete(cart_item)

    db.commit()

    return {
        "message": "Фильм куплен",
        "movie_id": movie_id,
        "price": license_.price,
        "currency": license_.currency
    }


@router.get("/purchase/history")
def purchase_history(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    """История моих покупок"""
    licenses = db.query(License).filter(
        License.user_id == user.id
    ).order_by(License.id.desc()).all()

    result = []

    for lic in licenses:
        movie = db.query(Movie).filter(
            Movie.id == lic.movie_id
        ).first()

        result.append({
            "purchase_id": lic.id,
            "movie_id": lic.movie_id,
            "title": movie.title if movie else "Фильм удалён из каталога",
            "price": lic.price,
            "currency": lic.currency,
            "purchased_at": str(lic.purchased_at)
        })

    return result
