from pathlib import Path
from datetime import datetime, timezone

from fastapi import FastAPI, Depends
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from app.auth import (
    router as auth_router,
    get_current_user,
    get_db
)

from app.subscriptions import router as subscription_router

from app.database import Base, engine
from app.models import UserFilterSettings, OAuthAccount


ROOT = Path(__file__).parent

app = FastAPI(
    title="Teola Outreach",
    version="0.1.0"
)


# Подключение статических файлов.
app.mount(
    "/static",
    StaticFiles(directory=ROOT / "static"),
    name="static"
)


# Подключение авторизации и подписок.
app.include_router(auth_router)
app.include_router(subscription_router)


# Создание таблиц базы данных при запуске.
@app.on_event("startup")
def create_database_tables():
    Base.metadata.create_all(bind=engine)


# ===== НАСТРОЙКИ ПОИСКА =====

class SearchSettings(BaseModel):
    marketplace: str = "Ozon"
    category: str = "Бытовая техника"
    daily_target: int = Field(default=30, ge=1, le=500)
    criteria: list[str] = ["Слабые карточки"]


settings = SearchSettings()


# ===== НАСТРОЙКИ ФИЛЬТРОВ =====

class FilterSettingsRequest(BaseModel):
    visual_enabled: bool = True
    visual_max: int = Field(default=5, ge=0, le=10)

    reviews_enabled: bool = False
    reviews_max: int = Field(default=5000, ge=0, le=10000)

    photos_enabled: bool = False
    photos_max: int = Field(default=10, ge=1, le=20)

    rating_enabled: bool = False
    rating_max: float = Field(default=4.0, ge=3.0, le=5.0)


# ===== ГЛАВНАЯ СТРАНИЦА =====

@app.get("/")
def dashboard():
    return FileResponse(ROOT / "static" / "index.html")


# ===== СТАТУС ПРИЛОЖЕНИЯ =====

@app.get("/api/status")
def get_status():
    return {
        "product": "Teola Outreach",
        "version": "0.1.0",
        "state": "prototype",
        "message": "Демонстрационный режим. Источники данных и отправка не подключены."
    }


# ===== ЗАГРУЗКА НАСТРОЕК ПОИСКА =====

@app.get("/api/settings")
def get_settings():
    return settings.model_dump()


# ===== СОХРАНЕНИЕ НАСТРОЕК ПОИСКА =====

@app.post("/api/settings")
def save_settings(new_settings: SearchSettings):
    global settings
    settings = new_settings

    return {
        "saved": True,
        "settings": settings.model_dump()
    }


# ===== ЗАГРУЗКА И СОХРАНЕНИЕ ФИЛЬТРОВ =====

@app.get("/api/filters")
def get_filter_settings(
    user=Depends(get_current_user),
    db=Depends(get_db)
):
    saved = db.query(UserFilterSettings).filter(
        UserFilterSettings.user_id == user.id
    ).first()

    if not saved:
        return FilterSettingsRequest().model_dump()

    return {
        "visual_enabled": saved.visual_enabled,
        "visual_max": saved.visual_max,

        "reviews_enabled": saved.reviews_enabled,
        "reviews_max": saved.reviews_max,

        "photos_enabled": saved.photos_enabled,
        "photos_max": saved.photos_max,

        "rating_enabled": saved.rating_enabled,
        "rating_max": saved.rating_max
    }


@app.post("/api/filters")
def save_filter_settings(
    data: FilterSettingsRequest,
    user=Depends(get_current_user),
    db=Depends(get_db)
):
    saved = db.query(UserFilterSettings).filter(
        UserFilterSettings.user_id == user.id
    ).first()

    if not saved:
        saved = UserFilterSettings(user_id=user.id)
        db.add(saved)

    saved.visual_enabled = data.visual_enabled
    saved.visual_max = data.visual_max

    saved.reviews_enabled = data.reviews_enabled
    saved.reviews_max = data.reviews_max

    saved.photos_enabled = data.photos_enabled
    saved.photos_max = data.photos_max

    saved.rating_enabled = data.rating_enabled
    saved.rating_max = data.rating_max

    saved.updated_at = datetime.now(timezone.utc)

    db.commit()
    db.refresh(saved)

    return {
        "saved": True,
        "message": "Настройки фильтров сохранены.",
        "settings": data.model_dump()
    }

# ===== КОНЕЦ ЗАГРУЗКИ И СОХРАНЕНИЯ ФИЛЬТРОВ =====