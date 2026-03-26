from pymongo import MongoClient
from pymongo.errors import PyMongoError
from ..core.config import settings

client = MongoClient(settings.MONGODB_URI, serverSelectionTimeoutMS=1500)
db = client[settings.MONGODB_DB_NAME]

staff_collection = db["staff"]
beds_collection = db["beds"]
settings_collection = db["settings"]
patients_collection = db["patients"]


def seed_mongo_defaults() -> None:
    """Seed required collections with sensible defaults on first run."""
    wards = {
        "Neurology": [f"A-{i:02d}" for i in range(1, 11)],
        "Cardiology": [f"B-{i:02d}" for i in range(1, 11)],
        "Orthopedics": [f"C-{i:02d}" for i in range(1, 11)],
        "General": [f"D-{i:02d}" for i in range(1, 9)],
        "Emergency": [f"E-{i:02d}" for i in range(1, 7)],
        "Oncology": [f"F-{i:02d}" for i in range(1, 9)],
    }

    # Remove accidental duplicates from prior runs before creating unique index.
    seen = set()
    for row in beds_collection.find({}, {"_id": 1, "bed_id": 1}).sort("_id", 1):
        bid = row.get("bed_id")
        if not bid:
            beds_collection.delete_one({"_id": row["_id"]})
            continue
        if bid in seen:
            beds_collection.delete_one({"_id": row["_id"]})
        else:
            seen.add(bid)

    beds_collection.create_index("bed_id", unique=True)
    patients_collection.create_index("patient_id", unique=True)

    for ward, bed_ids in wards.items():
        for bed_id in bed_ids:
            beds_collection.update_one(
                {"bed_id": bed_id},
                {
                    "$setOnInsert": {
                        "bed_id": bed_id,
                        "ward": ward,
                        "status": "available",
                        "patient_id": None,
                    }
                },
                upsert=True,
            )

    if settings_collection.count_documents({"user_id": "default-user"}) == 0:
        settings_collection.insert_one({
            "user_id": "default-user",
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
        })


def ping_mongo() -> bool:
    try:
        client.admin.command("ping")
        return True
    except PyMongoError:
        return False
