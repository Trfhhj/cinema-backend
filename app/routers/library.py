from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User, License, Movie
from app.schemas import MovieResponse
from app.auth import get_current_user

router = APIRouter(prefix="/api/library", tags=["Библиотека"])


@router.get("", response_model=list[MovieResponse])
def get_my_library(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """Мои купленные фильмы"""
    licenses = db.query(License).filter(License.user_id == user.id).all()
    movie_ids = [l.movie_id for l in licenses]
    movies = db.query(Movie).filter(Movie.id.in_(movie_ids)).all()
    return movies


@router.get("/access/{movie_id}")
def check_access(
    movie_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    """Проверка доступа к фильму"""
    license_ = db.query(License).filter(
        License.user_id == user.id,
        License.movie_id == movie_id
    ).first()
    if not license_:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Фильма нет в вашей библиотеке"
        )
    return {
        "has_access": True,
        "movie_id": movie_id,
        "purchased_at": license_.purchased_at
    }
