
from fastapi import APIRouter, Depends, HTTPException, status, Path
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Movie, User
from app.schemas import MovieCreate, MovieUpdate, MovieResponse
from app.auth import get_current_admin

router = APIRouter(tags=["Фильмы"])


# ПУБЛИЧНЫЕ ЭНДПОИНТЫ

@router.get("/api/movies", response_model=list[MovieResponse])
def get_all_movies(db: Session = Depends(get_db)):
    """Получить список всех фильмов"""
    movies = db.query(Movie).all()
    return movies


@router.get("/api/movies/search", response_model=list[MovieResponse])
def search_movies(
    query: str,
    db: Session = Depends(get_db)
):
    """Поиск фильмов по названию и описанию (публичный, регистронезависимый)"""
    q = query.strip().lower()
    if len(q) < 1:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Пустой поисковый запрос"
        )
    all_movies = db.query(Movie).all()
    found = [
        m for m in all_movies
        if q in (m.title or "").lower() or q in (m.description or "").lower()
    ]
    return found


@router.get("/api/movies/{movie_id}", response_model=MovieResponse)
def get_movie(
    movie_id: int = Path(ge=1, le=9223372036854775807),
    db: Session = Depends(get_db)
):
    """Получить информацию о конкретном фильме по ID"""
    movie = db.query(Movie).filter(Movie.id == movie_id).first()
    if not movie:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Фильм не найден"
        )
    return movie


# АДМИНСКИЕ ЭНДПОИНТЫ (только для is_admin=True)

@router.post("/api/admin/movies", response_model=MovieResponse, status_code=status.HTTP_201_CREATED)
def create_movie(
    movie_data: MovieCreate,
    db: Session = Depends(get_db),
    admin: User = Depends(get_current_admin)
):
    """Добавить новый фильм (только админ)"""
    new_movie = Movie(**movie_data.model_dump())
    db.add(new_movie)
    db.commit()
    db.refresh(new_movie)
    return new_movie


@router.put("/api/admin/movies/{movie_id}", response_model=MovieResponse)
def update_movie(
    movie_id: int,
    movie_data: MovieUpdate,
    db: Session = Depends(get_db),
    admin: User = Depends(get_current_admin)
):
    """Обновить данные фильма (только админ)"""
    movie = db.query(Movie).filter(Movie.id == movie_id).first()
    if not movie:
        raise HTTPException(status_code=404, detail="Фильм не найден")

    # Обновляем только те поля, которые пришли в запросе
    update_data = movie_data.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(movie, key, value)

    db.commit()
    db.refresh(movie)
    return movie


@router.delete("/api/admin/movies/{movie_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_movie(
    movie_id: int,
    db: Session = Depends(get_db),
    admin: User = Depends(get_current_admin)
):
    """Удалить фильм (только админ)"""
    movie = db.query(Movie).filter(Movie.id == movie_id).first()
    if not movie:
        raise HTTPException(status_code=404, detail="Фильм не найден")

    db.delete(movie)
    db.commit()
    return None
