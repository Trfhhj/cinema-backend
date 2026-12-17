
from fastapi import FastAPI

from app.database import Base, engine
from app import models  # noqa: F401
from app.routers import auth as auth_router
from app.routers import movies as movies_router
from app.routers import cart as cart_router
from app.routers import purchase as purchase_router
from app.routers import library as library_router
from app.routers import ratings as ratings_router
from app.routers import wishlist as wishlist_router
from app.routers import subscription as subscription_router

Base.metadata.create_all(bind=engine)

app = FastAPI(title="Кинотеатр API")


@app.middleware("http")
async def add_security_headers(request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    return response


# Подключаем роутеры
app.include_router(auth_router.router)
app.include_router(movies_router.router)
app.include_router(cart_router.router)
app.include_router(purchase_router.router)
app.include_router(library_router.router)
app.include_router(ratings_router.router)
app.include_router(wishlist_router.router)
app.include_router(subscription_router.router)


@app.get("/")
def read_root():
    return {"message": "Кинотеатр работает!"}

