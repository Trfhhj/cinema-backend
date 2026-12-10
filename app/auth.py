import os
from datetime import datetime, timedelta, timezone
from dotenv import load_dotenv

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
import jwt
from passlib.context import CryptContext
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User

# Загружаем переменные из файла .env
load_dotenv()

# НАСТРОЙКИ БЕЗОПАСНОСТИ 
# Ключ читается из .env. Если его там нет, будет ошибка.
SECRET_KEY = os.getenv("SECRET_KEY")
if not SECRET_KEY:
    raise ValueError("Критическая ошибка: SECRET_KEY не задан в файле .env")

ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60  # токен живёт 1 час

# Контекст для хеширования паролей
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# Схема для извлечения токена из заголовка Authorization
security = HTTPBearer()


# ФУНКЦИИ ДЛЯ ПАРОЛЕЙ 
def get_password_hash(password: str) -> str:
    """Превращает пароль в нечитаемый хеш"""
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Проверяет, совпадает ли введённый пароль с хешем в базе"""
    return pwd_context.verify(plain_password, hashed_password)


# ФУНКЦИИ ДЛЯ JWT-ТОКЕНОВ 
def create_access_token(data: dict) -> str:
    """Создаёт JWT-токен с полезной нагрузкой data"""
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt


# ЗАВИСИМОСТЬ ДЛЯ ПОЛУЧЕНИЯ ТЕКУЩЕГО ПОЛЬЗОВАТЕЛЯ 
def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
) -> User:
    """
    Извлекает пользователя из JWT-токена.
    Если токен невалидный или пользователь не найден — возвращает 401.
    """
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Не удалось проверить учетные данные",
        headers={"WWW-Authenticate": "Bearer"},
    )

    token = credentials.credentials
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        email: str = payload.get("sub")
        if email is None:
            raise credentials_exception
    except jwt.InvalidTokenError:
        raise credentials_exception

    user = db.query(User).filter(User.email == email).first()
    if user is None:
        raise credentials_exception
    return user


# ЗАВИСИМОСТЬ ДЛЯ ПРОВЕРКИ ПРАВ АДМИНИСТРАТОРА 
def get_current_admin(current_user: User = Depends(get_current_user)) -> User:
    """Пропускает только пользователей с is_admin=True"""
    if not current_user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Недостаточно прав. Требуется роль администратора."
        )
    return current_user