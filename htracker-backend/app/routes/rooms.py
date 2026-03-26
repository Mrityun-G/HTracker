from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from ..database.database import get_db
from ..models import models
from ..schemas import schemas
from ..services.auth import get_current_user, check_role

router = APIRouter(prefix="/rooms", tags=["Rooms"])

@router.get("/", response_model=List[schemas.Room])
async def list_rooms(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    return db.query(models.Room).all()

@router.post("/assign", response_model=schemas.Room)
async def assign_room(
    data: schemas.RoomAssign, 
    db: Session = Depends(get_db),
    current_user: models.User = Depends(check_role([models.UserRole.ADMIN, models.UserRole.NURSE]))
):
    db_room = db.query(models.Room).filter(models.Room.id == data.room_id).first()
    if not db_room:
        raise HTTPException(status_code=404, detail="Room not found")
        
    if db_room.status != models.RoomStatus.FREE:
        raise HTTPException(status_code=400, detail="Room is not free")
        
    db_patient = db.query(models.Patient).filter(models.Patient.id == data.patient_id).first()
    if not db_patient:
        raise HTTPException(status_code=404, detail="Patient not found")
        
    # Check if patient already has a room
    existing_room = db.query(models.Room).filter(models.Room.patient_id == data.patient_id).first()
    if existing_room:
        raise HTTPException(status_code=400, detail=f"Patient already assigned to Room {existing_room.room_number}")
        
    db_room.patient_id = data.patient_id
    db_room.status = models.RoomStatus.OCCUPIED
    db.commit()
    db.refresh(db_room)
    return db_room

@router.post("/release/{room_id}", response_model=schemas.Room)
async def release_room(
    room_id: int, 
    db: Session = Depends(get_db),
    current_user: models.User = Depends(check_role([models.UserRole.ADMIN, models.UserRole.NURSE]))
):
    db_room = db.query(models.Room).filter(models.Room.id == room_id).first()
    if not db_room:
        raise HTTPException(status_code=404, detail="Room not found")
        
    db_room.patient_id = None
    db_room.status = models.RoomStatus.CLEANING
    db.commit()
    db.refresh(db_room)
    return db_room

@router.post("/set-free/{room_id}", response_model=schemas.Room)
async def mark_room_free(
    room_id: int, 
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    db_room = db.query(models.Room).filter(models.Room.id == room_id).first()
    if not db_room:
        raise HTTPException(status_code=404, detail="Room not found")
        
    db_room.status = models.RoomStatus.FREE
    db.commit()
    db.refresh(db_room)
    return db_room
