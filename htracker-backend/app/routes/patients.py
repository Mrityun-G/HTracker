from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from typing import Optional, Literal
from pymongo.errors import PyMongoError
from ..database.mongodb import beds_collection, patients_collection
from ..services.realtime import realtime_manager

router = APIRouter(prefix="/patients", tags=["Patients"])

PatientStatus = Literal["stable", "warning", "critical"]


class PatientCreate(BaseModel):
    patient_id: Optional[str] = None
    name: str = Field(min_length=1)
    age: int = Field(ge=0)
    gender: str = Field(min_length=1)
    ward: str = Field(min_length=1)
    bed_id: Optional[str] = None
    blood: str = "NA"
    heart_rate: int = 75
    status: PatientStatus = "stable"


class PatientUpdate(BaseModel):
    name: Optional[str] = None
    age: Optional[int] = Field(default=None, ge=0)
    gender: Optional[str] = None
    ward: Optional[str] = None
    blood: Optional[str] = None
    heart_rate: Optional[int] = None
    status: Optional[PatientStatus] = None


def _sanitize(doc: dict) -> dict:
    if not doc:
        return doc
    doc.pop("_id", None)
    return doc


def _next_patient_id() -> str:
    ids = [
        row.get("patient_id", "")
        for row in patients_collection.find({}, {"patient_id": 1, "_id": 0})
    ]
    nums = []
    for pid in ids:
        if isinstance(pid, str) and pid.startswith("P") and pid[1:].isdigit():
            nums.append(int(pid[1:]))
    next_num = (max(nums) + 1) if nums else 1
    return f"P{next_num:03d}"


@router.post("")
async def create_patient(payload: PatientCreate):
    try:
        patient_id = payload.patient_id or _next_patient_id()
        if patients_collection.find_one({"patient_id": patient_id}):
            raise HTTPException(status_code=400, detail="patient_id already exists")

        patient = {
            "patient_id": patient_id,
            "name": payload.name.strip(),
            "age": payload.age,
            "gender": payload.gender,
            "ward": payload.ward,
            "bed_id": None,
            "blood": payload.blood,
            "heart_rate": payload.heart_rate,
            "status": payload.status,
        }

        patients_collection.insert_one(patient)
        response_patient = dict(patient)
        response_patient.pop("_id", None)
        await realtime_manager.broadcast({"type": "PATIENT_CREATED", "patient": response_patient})
        return response_patient
    except PyMongoError as exc:
        raise HTTPException(status_code=503, detail=f"MongoDB unavailable: {exc}") from exc


@router.get("")
async def list_patients():
    try:
        return [
            _sanitize(p)
            for p in patients_collection.find({}, {"_id": 0}).sort("patient_id", 1)
        ]
    except PyMongoError as exc:
        raise HTTPException(status_code=503, detail=f"MongoDB unavailable: {exc}") from exc


@router.put("/{patient_id}")
async def update_patient(patient_id: str, payload: PatientUpdate):
    try:
        current = patients_collection.find_one({"patient_id": patient_id})
        if not current:
            raise HTTPException(status_code=404, detail="Patient not found")

        updates = payload.model_dump(exclude_none=True)
        if "name" in updates:
            updates["name"] = updates["name"].strip()
            if not updates["name"]:
                raise HTTPException(status_code=400, detail="Patient name cannot be empty")

        if updates:
            patients_collection.update_one({"patient_id": patient_id}, {"$set": updates})

        updated = patients_collection.find_one({"patient_id": patient_id}, {"_id": 0})
        await realtime_manager.broadcast({"type": "PATIENT_UPDATED", "patient": updated})
        return updated
    except PyMongoError as exc:
        raise HTTPException(status_code=503, detail=f"MongoDB unavailable: {exc}") from exc


@router.delete("/{patient_id}")
async def delete_patient(patient_id: str):
    try:
        patient = patients_collection.find_one({"patient_id": patient_id})
        if not patient:
            raise HTTPException(status_code=404, detail="Patient not found")

        if patient.get("bed_id"):
            bed = beds_collection.find_one({"bed_id": patient["bed_id"]})
            if bed:
                freed_bed = {
                    "bed_id": bed["bed_id"],
                    "ward": bed["ward"],
                    "status": "available",
                    "patient_id": None,
                }
                beds_collection.update_one({"bed_id": bed["bed_id"]}, {"$set": freed_bed})
                await realtime_manager.broadcast({"type": "BED_UPDATED", "bed": freed_bed})

        patients_collection.delete_one({"patient_id": patient_id})
        await realtime_manager.broadcast({"type": "PATIENT_DELETED", "patient_id": patient_id})
        return {"deleted": True, "patient_id": patient_id}
    except PyMongoError as exc:
        raise HTTPException(status_code=503, detail=f"MongoDB unavailable: {exc}") from exc
