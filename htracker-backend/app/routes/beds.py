from fastapi import APIRouter, HTTPException, WebSocket, WebSocketDisconnect
from pydantic import BaseModel, Field
from typing import Literal, Optional
from pymongo.errors import PyMongoError
from ..database.mongodb import beds_collection, patients_collection
from ..services.realtime import realtime_manager

router = APIRouter(prefix="/beds", tags=["Beds"])

BedStatus = Literal["available", "occupied", "cleaning", "reserved"]


class BedStatusUpdate(BaseModel):
    status: BedStatus
    patient_id: Optional[str] = None


class BedAssignRequest(BaseModel):
    patient_id: str = Field(min_length=1)
def _sanitize_bed(doc: dict) -> dict:
    if not doc:
        return doc
    doc.pop("_id", None)
    return doc


@router.get("")
async def list_beds():
    try:
        beds = [
            _sanitize_bed(bed)
            for bed in beds_collection.find({}, {"_id": 0}).sort("bed_id", 1)
        ]
        return beds
    except PyMongoError as exc:
        raise HTTPException(status_code=503, detail=f"MongoDB unavailable: {exc}") from exc


@router.put("/{bed_id}")
async def update_bed_status(bed_id: str, payload: BedStatusUpdate):
    try:
        bed = beds_collection.find_one({"bed_id": bed_id})
    except PyMongoError as exc:
        raise HTTPException(status_code=503, detail=f"MongoDB unavailable: {exc}") from exc

    if not bed:
        raise HTTPException(status_code=404, detail="Bed not found")

    if payload.status == "occupied" and not payload.patient_id:
        raise HTTPException(status_code=400, detail="occupied status requires patient_id")

    target_patient = payload.patient_id

    if payload.status == "available":
        target_patient = None

    if payload.status == "cleaning" and payload.patient_id is not None:
        raise HTTPException(status_code=400, detail="cleaning status cannot include patient_id")

    if payload.status == "occupied":
        patient = patients_collection.find_one({"patient_id": target_patient})
        if not patient:
            raise HTTPException(status_code=404, detail="Patient not found")
        if patient.get("bed_id") and patient.get("bed_id") != bed_id:
            raise HTTPException(status_code=400, detail=f"Patient already assigned to bed {patient['bed_id']}")

    prev_patient = bed.get("patient_id")

    updated = {
        "bed_id": bed_id,
        "ward": bed["ward"],
        "status": payload.status,
        "patient_id": target_patient,
    }

    beds_collection.update_one({"bed_id": bed_id}, {"$set": updated})
    if prev_patient and prev_patient != target_patient:
        patients_collection.update_one({"patient_id": prev_patient}, {"$set": {"bed_id": None}})
        await realtime_manager.broadcast({"type": "PATIENT_UPDATED", "patient": patients_collection.find_one({"patient_id": prev_patient}, {"_id": 0})})

    if target_patient:
        patients_collection.update_one({"patient_id": target_patient}, {"$set": {"bed_id": bed_id, "ward": bed["ward"]}})
        await realtime_manager.broadcast({"type": "PATIENT_UPDATED", "patient": patients_collection.find_one({"patient_id": target_patient}, {"_id": 0})})

    await realtime_manager.broadcast({"type": "BED_UPDATED", "bed": updated})

    return updated


@router.put("/{bed_id}/assign")
async def assign_bed(bed_id: str, payload: BedAssignRequest):
    try:
        bed = beds_collection.find_one({"bed_id": bed_id})
    except PyMongoError as exc:
        raise HTTPException(status_code=503, detail=f"MongoDB unavailable: {exc}") from exc

    if not bed:
        raise HTTPException(status_code=404, detail="Bed not found")

    if bed["status"] == "cleaning":
        raise HTTPException(status_code=400, detail="Cannot assign while bed is cleaning")

    if bed["status"] == "occupied":
        raise HTTPException(status_code=400, detail="Bed is already occupied")

    patient = patients_collection.find_one({"patient_id": payload.patient_id})
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found")

    if patient.get("bed_id") and patient.get("bed_id") != bed_id:
        raise HTTPException(status_code=400, detail=f"Patient already assigned to bed {patient['bed_id']}")

    updated = {
        "bed_id": bed_id,
        "ward": bed["ward"],
        "status": "occupied",
        "patient_id": payload.patient_id,
    }
    beds_collection.update_one({"bed_id": bed_id}, {"$set": updated})
    patients_collection.update_one(
        {"patient_id": payload.patient_id},
        {"$set": {"bed_id": bed_id, "ward": bed["ward"]}},
    )
    await realtime_manager.broadcast({"type": "BED_UPDATED", "bed": updated})
    await realtime_manager.broadcast({"type": "PATIENT_UPDATED", "patient": patients_collection.find_one({"patient_id": payload.patient_id}, {"_id": 0})})
    return updated


@router.put("/{bed_id}/free")
async def free_bed(bed_id: str):
    try:
        bed = beds_collection.find_one({"bed_id": bed_id})
    except PyMongoError as exc:
        raise HTTPException(status_code=503, detail=f"MongoDB unavailable: {exc}") from exc

    if not bed:
        raise HTTPException(status_code=404, detail="Bed not found")

    prev_patient = bed.get("patient_id")
    updated = {
        "bed_id": bed_id,
        "ward": bed["ward"],
        "status": "available",
        "patient_id": None,
    }
    beds_collection.update_one({"bed_id": bed_id}, {"$set": updated})
    if prev_patient:
        patients_collection.update_one({"patient_id": prev_patient}, {"$set": {"bed_id": None}})
        await realtime_manager.broadcast({"type": "PATIENT_UPDATED", "patient": patients_collection.find_one({"patient_id": prev_patient}, {"_id": 0})})
    await realtime_manager.broadcast({"type": "BED_UPDATED", "bed": updated})
    return updated


@router.websocket("/ws")
async def beds_websocket(websocket: WebSocket):
    await realtime_manager.connect(websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        realtime_manager.disconnect(websocket)
