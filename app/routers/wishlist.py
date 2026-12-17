from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User, Movie, WishlistItem, License
from app.schemas import WishlistItemResponse
from app.auth import get_current_user

router = APIRouter(prefix="/api/wishlist", tags=["Wishlist"])


@router.get("", response_model=list[WishlistItemResponse])
def get_wishlist(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """Мой список желаемого"""
    return db.query(WishlistItem).filter(WishlistItem.user_id == user.id).all()


@router.post("", response_model=WishlistItemResponse, status_code=status.HTTP_201_CREATED)
def add_to_wishlist(
    movie_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    """Добавить фильм в список желаемого"""
    movie = db.query(Movie).filter(Movie.id == movie_id).first()
    if not movie:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Фильм не найден")

    # Уже куплен — незачем добавлять в желаемое
    already_owned = db.query(License).filter(
        License.user_id == user.id,
        License.movie_id == movie_id
    ).first()
    if already_owned:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Фильм уже есть в вашей библиотеке"
        )

    already = db.query(WishlistItem).filter(
        WishlistItem.user_id == user.id,
        WishlistItem.movie_id == movie_id
    ).first()
    if already:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Фильм уже в списке желаемого"
        )

    item = WishlistItem(user_id=user.id, movie_id=movie_id)
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


@router.delete("/{movie_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_from_wishlist(
    movie_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    """Удалить фильм из списка желаемого"""
    item = db.query(WishlistItem).filter(
        WishlistItem.user_id == user.id,
        WishlistItem.movie_id == movie_id
    ).first()
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Фильма нет в списке желаемого")

    db.delete(item)
    db.commit()
    return None
