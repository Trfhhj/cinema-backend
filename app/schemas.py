
from typing import Literal

from datetime import datetime
from pydantic import BaseModel, EmailStr, Field, ConfigDict


class UserRegister(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=128)
    first_name: str | None = None
    last_name: str | None = None


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class UserResponse(BaseModel):
    id: int
    email: EmailStr
    first_name: str | None
    last_name: str | None
    is_admin: bool
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class LoginResponse(BaseModel):
    access_token: str
    token_type: str
    user: UserResponse


class MovieResponse(BaseModel):
    id: int
    title: str
    description: str | None
    genre: str | None
    price: float
    currency: str
    is_available_for_purchase: bool
    is_available_in_subscription: bool
    preview_image_url: str | None
    average_rating: float
    total_ratings: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class MovieCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=255)
    description: str | None = None
    genre: str | None = None
    price: float = Field(..., gt=0, description="Цена должна быть больше 0")
    currency: Literal["RUB", "USD", "EUR"] = "RUB"
    is_available_for_purchase: bool = True
    is_available_in_subscription: bool = False
    preview_image_url: str | None = None
    video_url: str | None = None


class MovieUpdate(BaseModel):
    title: str | None = Field(None, min_length=1, max_length=255)
    description: str | None = None
    genre: str | None = None
    price: float | None = Field(None, gt=0)
    currency: Literal["RUB", "USD", "EUR"] | None = None
    is_available_for_purchase: bool | None = None
    is_available_in_subscription: bool | None = None
    preview_image_url: str | None = None
    video_url: str | None = None


class CartItemAdd(BaseModel):
    movie_id: int


class PurchaseItemsRequest(BaseModel):
    movie_ids: list[int] = Field(..., min_length=1, description="ID фильмов для покупки")


class CartItemResponse(BaseModel):
    id: int
    movie_id: int
    added_at: datetime

    model_config = ConfigDict(from_attributes=True)


class RatingCreate(BaseModel):
    movie_id: int
    rating: int = Field(..., ge=1, le=5, description="Оценка от 1 до 5")


class WishlistItemResponse(BaseModel):
    id: int
    movie_id: int
    added_at: datetime

    model_config = ConfigDict(from_attributes=True)


class SubscriptionResponse(BaseModel):
    id: int
    plan: str
    started_at: datetime
    expires_at: datetime
    is_active: bool

    model_config = ConfigDict(from_attributes=True)
