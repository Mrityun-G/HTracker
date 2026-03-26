from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from ..database.database import get_db
from ..models import models
from ..schemas import schemas
from ..services.auth import get_current_user

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])

@router.get("/stats", response_model=schemas.DashboardStats)
async def get_dashboard_stats(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    total_patients = db.query(models.Patient).count()
    active_alerts = db.query(models.Alert).filter(models.Alert.is_read == False).count()
    
    total_rooms = db.query(models.Room).count()
    available_rooms = db.query(models.Room).filter(models.Room.status == models.RoomStatus.FREE).count()
    
    occupancy_rate = 0.0
    if total_rooms > 0:
        occupied_rooms = db.query(models.Room).filter(models.Room.status == models.RoomStatus.OCCUPIED).count()
        occupancy_rate = (occupied_rooms / total_rooms) * 100
        
    return {
        "total_patients": total_patients,
        "active_alerts": active_alerts,
        "available_beds": available_rooms,
        "occupancy_rate": round(occupancy_rate, 1)
    }

@router.get("/alerts", response_model=list[schemas.Alert])
async def list_recent_alerts(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    # Only show last 50 alerts
    return db.query(models.Alert).order_by(models.Alert.timestamp.desc()).limit(50).all()
