from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, EmailStr, Field
from typing import Literal
from pymongo.errors import PyMongoError
from ..database.mongodb import settings_collection

router = APIRouter(prefix="/settings", tags=["Settings"])


class NotificationSettings(BaseModel):
    critical: bool
    warning: bool
    info: bool
    email: bool
    sms: bool


class SecuritySettings(BaseModel):
    auto_logout: bool
    two_factor: bool


class HospitalSettings(BaseModel):
    name: str = Field(min_length=1)
    admin_email: EmailStr
    language: str = Field(min_length=1)
    timezone: str = Field(min_length=1)


class UserSettings(BaseModel):
    dark_mode: bool
    compact_view: bool
    high_contrast: bool
    font_size: Literal["small", "medium", "large"]
    notifications: NotificationSettings
    security: SecuritySettings
    hospital: HospitalSettings


DEFAULT_SETTINGS = {
    "dark_mode": False,
    "compact_view": False,
    "high_contrast": False,
    "font_size": "medium",
    "notifications": {
        "critical": True,
        "warning": True,
        "info": False,
        "email": True,
        "sms": False,
    },
    "security": {
        "auto_logout": True,
        "two_factor": False,
    },
    "hospital": {
        "name": "City General Hospital",
        "admin_email": "admin@cgh.health",
        "language": "English",
        "timezone": "Asia/Kolkata",
    },
}


def _sanitize(doc: dict) -> dict:
    if not doc:
        return doc
    doc.pop("_id", None)
    return doc


@router.get("/{user_id}")
async def get_settings(user_id: str):
    try:
        saved = settings_collection.find_one({"user_id": user_id})
        if not saved:
            settings_collection.insert_one({"user_id": user_id, **DEFAULT_SETTINGS})
            saved = settings_collection.find_one({"user_id": user_id})

        return _sanitize(saved)
    except PyMongoError as exc:
        raise HTTPException(status_code=503, detail=f"MongoDB unavailable: {exc}") from exc


@router.put("/{user_id}")
async def update_settings(user_id: str, payload: UserSettings):
    try:
        settings_collection.update_one(
            {"user_id": user_id},
            {"$set": {"user_id": user_id, **payload.model_dump()}},
            upsert=True,
        )
        updated = settings_collection.find_one({"user_id": user_id})
        if not updated:
            raise HTTPException(status_code=500, detail="Unable to save settings")
        return _sanitize(updated)
    except PyMongoError as exc:
        raise HTTPException(status_code=503, detail=f"MongoDB unavailable: {exc}") from exc
