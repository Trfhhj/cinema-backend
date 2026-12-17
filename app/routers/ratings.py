from fastapi import APIRouter, Depends, HTTPException, status, Path
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User, Movie, Rating, License
from app.schemas import RatingCreate
from app.auth import get_current_user

router = APIRouter(prefix="/api/ratings", tags=["Рейтинги"])


@router.post("", status_code=status.HTTP_201_CREATED)
def set_rating(
    rating_data: RatingCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    """Поставить рейтинг фильму (только купленным)"""
    movie = db.query(Movie).filter(Movie.id == rating_data.movie_id).first()
    if not movie:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Фильм не найден")

    license_ = db.query(License).filter(
        License.user_id == user.id,
        License.movie_id == rating_data.movie_id
    ).first()
    if not license_:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Рейтинг можно ставить только купленным фильмам"
        )

    existing = db.query(Rating).filter(
        Rating.user_id == user.id,
        Rating.movie_id == rating_data.movie_id
    ).first()
    if existing:
        existing.rating = rating_data.rating
    else:
        existing = Rating(user_id=user.id, movie_id=rating_data.movie_id, rating=rating_data.rating)
        db.add(existing)

    # ФИКС: отправляем изменения в БД до пересчёта, иначе список будет пуст
    # (у нас autoflush=False)
    db.flush()

    all_ratings = db.query(Rating).filter(Rating.movie_id == rating_data.movie_id).all()
    movie.average_rating = round(sum(r.rating for r in all_ratings) / len(all_ratings), 1)
    movie.total_ratings = len(all_ratings)

    db.commit()
    return {"message": "Рейтинг сохранён", "movie_id": rating_data.movie_id,
            "average_rating": movie.average_rating, "total_ratings": movie.total_ratings}


@router.get("/movies/{movie_id}")
def get_movie_rating(
    movie_id: int = Path(ge=1, le=9223372036854775807),
    db: Session = Depends(get_db)
):
    movie = db.query(Movie).filter(Movie.id == movie_id).first()

    if not movie:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Фильм не найден"
        )

    return {
        "movie_id": movie_id,
        "average_rating": movie.average_rating,
        "total_ratings": movie.total_ratings
    }

@router.delete("/movies/{movie_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_my_rating(
    movie_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    """Удалить свой рейтинг"""
    rating = db.query(Rating).filter(
        Rating.user_id == user.id,
        Rating.movie_id == movie_id
    ).first()
    if not rating:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ваш рейтинг не найден")

    db.delete(rating)

    # flush до пересчёта, иначе удалённый рейтинг ещё попадёт в выборку
    db.flush()

    movie = db.query(Movie).filter(Movie.id == movie_id).first()
    if movie:
        remaining = db.query(Rating).filter(Rating.movie_id == movie_id).all()
        if remaining:
            movie.average_rating = round(sum(r.rating for r in remaining) / len(remaining), 1)
            movie.total_ratings = len(remaining)
        else:
            movie.average_rating = 0.0
            movie.total_ratings = 0
    db.commit()
    return None
