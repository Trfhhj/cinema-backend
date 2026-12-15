
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User, Movie, CartItem, License
from app.schemas import CartItemAdd, CartItemResponse
from app.auth import get_current_user

router = APIRouter(prefix="/api/cart", tags=["Корзина"])


@router.get("", response_model=list[CartItemResponse])
def get_cart(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """Просмотр корзины текущего пользователя"""
    items = db.query(CartItem).filter(CartItem.user_id == user.id).all()
    return items


@router.post("/add", response_model=CartItemResponse, status_code=status.HTTP_201_CREATED)
def add_to_cart(
    item_data: CartItemAdd,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    """Добавить фильм в корзину"""
    movie = db.query(Movie).filter(Movie.id == item_data.movie_id).first()

    if not movie:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Фильм не найден"
        )

    # Проверяем, доступен ли фильм для покупки
    if not movie.is_available_for_purchase:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Фильм недоступен для покупки"
        )

    # Нельзя добавить в корзину то, что уже куплено
    already_owned = db.query(License).filter(
        License.user_id == user.id,
        License.movie_id == item_data.movie_id
    ).first()

    if already_owned:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Фильм уже есть в вашей библиотеке"
        )

    # Не дублируем один и тот же фильм в корзине
    already_in_cart = db.query(CartItem).filter(
        CartItem.user_id == user.id,
        CartItem.movie_id == item_data.movie_id
    ).first()

    if already_in_cart:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Фильм уже находится в корзине"
        )

    item = CartItem(user_id=user.id, movie_id=item_data.movie_id)
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


@router.delete("/remove/{movie_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_from_cart(
    movie_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    """Удалить фильм из корзины"""
    item = db.query(CartItem).filter(
        CartItem.user_id == user.id,
        CartItem.movie_id == movie_id
    ).first()

    if not item:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Фильма нет в корзине"
        )

    db.delete(item)
    db.commit()
    return None

