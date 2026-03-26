from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel, Field
from typing import List, Optional, Literal
from datetime import datetime
from pymongo import ReturnDocument
from bson import ObjectId
from ..database.mongodb import staff_collection
from pymongo.errors import PyMongoError

router = APIRouter(prefix="/staff", tags=["Staff"])

class StaffBase(BaseModel):
    name: str = Field(..., description="Staff Member Name")
    role: Literal["doctor", "nurse", "head_nurse"] = Field(..., description="Role in the hospital")

class StaffCreate(StaffBase):
    pass

class StaffUpdate(BaseModel):
    status: Literal["on-duty", "off-duty"]

class StaffResponse(StaffBase):
    id: str = Field(..., alias="_id")
    status: str
    created_at: datetime

    class Config:
        populate_by_name = True

def _format_staff(doc: dict) -> dict:
    if not doc:
        return doc
    doc["_id"] = str(doc["_id"])
    return doc

@router.post("/login", response_model=StaffResponse)
async def login_staff(staff: StaffCreate):
    try:
        # Check if staff exists
        existing = staff_collection.find_one({"name": staff.name, "role": staff.role})
        
        if existing:
            # Update status to on-duty
            updated = staff_collection.find_one_and_update(
                {"_id": existing["_id"]},
                {"$set": {"status": "on-duty"}},
                return_document=ReturnDocument.AFTER
            )
            return _format_staff(updated)
        else:
            # Create new staff entry
            new_staff = {
                "name": staff.name,
                "role": staff.role,
                "status": "on-duty",
                "created_at": datetime.utcnow()
            }
            result = staff_collection.insert_one(new_staff)
            created = staff_collection.find_one({"_id": result.inserted_id})
            return _format_staff(created)
            
    except PyMongoError as exc:
        raise HTTPException(status_code=503, detail=f"Database error: {exc}")

@router.get("/", response_model=List[StaffResponse])
async def get_all_staff(on_duty_only: bool = False):
    try:
        query = {}
        if on_duty_only:
            query["status"] = "on-duty"
            
        cursor = staff_collection.find(query).sort("created_at", -1)
        staff_list = []
        for doc in cursor:
            staff_list.append(_format_staff(doc))
        return staff_list
    except PyMongoError as exc:
        raise HTTPException(status_code=503, detail=f"Database error: {exc}")

@router.post("/", response_model=StaffResponse)
async def add_staff_manually(staff: StaffCreate):
    try:
        new_staff = {
            "name": staff.name,
            "role": staff.role,
            "status": "off-duty",
            "created_at": datetime.utcnow()
        }
        result = staff_collection.insert_one(new_staff)
        created = staff_collection.find_one({"_id": result.inserted_id})
        return _format_staff(created)
    except PyMongoError as exc:
        raise HTTPException(status_code=503, detail=f"Database error: {exc}")

@router.put("/{staff_id}", response_model=StaffResponse)
async def update_staff_status(staff_id: str, payload: StaffUpdate):
    try:
        if not ObjectId.is_valid(staff_id):
            raise HTTPException(status_code=400, detail="Invalid staff ID")
            
        updated = staff_collection.find_one_and_update(
            {"_id": ObjectId(staff_id)},
            {"$set": {"status": payload.status}},
            return_document=ReturnDocument.AFTER
        )
        
        if not updated:
            raise HTTPException(status_code=404, detail="Staff not found")
            
        return _format_staff(updated)
    except PyMongoError as exc:
        raise HTTPException(status_code=503, detail=f"Database error: {exc}")

@router.delete("/{staff_id}")
async def delete_staff(staff_id: str):
    try:
        if not ObjectId.is_valid(staff_id):
            raise HTTPException(status_code=400, detail="Invalid staff ID")
            
        result = staff_collection.delete_one({"_id": ObjectId(staff_id)})
        if result.deleted_count == 0:
            raise HTTPException(status_code=404, detail="Staff not found")
            
        return {"message": "Staff deleted successfully"}
    except PyMongoError as exc:
        raise HTTPException(status_code=503, detail=f"Database error: {exc}")
