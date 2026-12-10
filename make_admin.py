from app.database import SessionLocal
from app.models import User

db = SessionLocal()
user = db.query(User).filter(User.email == "test2@example.com").first()

if user:
    user.is_admin = True
    db.commit()
    print(f"Пользователь {user.email} теперь АДМИНИСТРАТОР!")
else:
    print("Пользователь не найден. Сначала зарегистрируй его в Swagger.")
db.close()