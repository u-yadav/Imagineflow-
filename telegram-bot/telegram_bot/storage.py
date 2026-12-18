import logging
import os
from datetime import datetime, timezone
from typing import Any

import firebase_admin
from firebase_admin import credentials, firestore
from telegram import User

from .config import Settings

logger = logging.getLogger(__name__)


def init_firestore(settings: Settings) -> firestore.Client:
    if not firebase_admin._apps:
        if settings.firebase_credentials:
            if not os.path.isfile(settings.firebase_credentials):
                raise FileNotFoundError(
                    f"FIREBASE_CREDENTIALS file not found: {settings.firebase_credentials}"
                )
            firebase_admin.initialize_app(
                credentials.Certificate(settings.firebase_credentials)
            )
            logger.info("Firebase initialized from service-account credentials.")
        else:
            firebase_admin.initialize_app()
            logger.info("Firebase initialized with Application Default Credentials.")
    return firestore.client()


class UserStore:
    def __init__(self, client: firestore.Client) -> None:
        self.db = client

    def upsert_user(self, user: User) -> None:
        now = datetime.now(timezone.utc)
        reference = self.db.collection("users").document(str(user.id))
        existing = reference.get()
        common_fields = {
            "first_name": user.first_name or "",
            "username": user.username or "",
            "is_active": True,
            "last_seen": now,
        }
        if existing.exists:
            reference.update(common_fields)
        else:
            reference.set(
                {
                    **common_fields,
                    "user_id": user.id,
                    "images_generated": 0,
                    "joined_at": now,
                }
            )

    def get_active_user_ids(self) -> list[int]:
        documents = self.db.collection("users").where("is_active", "==", True).stream()
        user_ids: list[int] = []
        for document in documents:
            data = document.to_dict() or {}
            if "user_id" in data:
                user_ids.append(int(data["user_id"]))
        return user_ids

    def get_stats(self) -> dict[str, int]:
        total_users = active_users = inactive_users = total_images = 0
        for document in self.db.collection("users").stream():
            data: dict[str, Any] = document.to_dict() or {}
            total_users += 1
            if data.get("is_active", True):
                active_users += 1
            else:
                inactive_users += 1
            total_images += int(data.get("images_generated", 0))

        total_ads = sum(1 for _ in self.db.collection("ads").stream())
        return {
            "total_users": total_users,
            "active_users": active_users,
            "inactive_users": inactive_users,
            "total_images": total_images,
            "total_ads": total_ads,
        }

    def mark_user_inactive(self, user_id: int) -> None:
        try:
            self.db.collection("users").document(str(user_id)).update(
                {"is_active": False}
            )
        except Exception:
            logger.exception("Could not mark user %s inactive.", user_id)

    def increment_user_images(self, user_id: int) -> None:
        try:
            self.db.collection("users").document(str(user_id)).update(
                {"images_generated": firestore.Increment(1)}
            )
        except Exception:
            logger.exception("Could not increment image count for user %s.", user_id)

    def save_ad(self, ad: dict[str, Any]) -> None:
        self.db.collection("ads").document().set(ad)
