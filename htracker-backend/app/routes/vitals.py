from fastapi import APIRouter, Depends, HTTPException, status, WebSocket, WebSocketDisconnect
from sqlalchemy.orm import Session
from ..database.database import get_db
from ..models import models
from ..schemas import schemas
from ..services.notifications import manager, send_external_alert
from ..core.config import settings
from datetime import datetime

router = APIRouter(prefix="/vitals", tags=["Vitals"])

@router.post("/", response_model=schemas.Vital)
async def post_vital(
    vital: schemas.VitalCreate, 
    db: Session = Depends(get_db)
):
    # Store in DB
    db_vital = models.Vital(**vital.model_dump())
    db.add(db_vital)
    db.commit()
    db.refresh(db_vital)
    
    # Broadcast to all dashboard connections
    await manager.broadcast({
        "type": "VITAL_UPDATE",
        "patient_id": vital.patient_id,
        "data": {
            "heart_rate": vital.heart_rate,
            "oxygen_level": vital.oxygen_level,
            "temperature": vital.temperature,
            "timestamp": datetime.utcnow().isoformat()
        }
    })
    
    # Check for Emergency
    patient = db.query(models.Patient).filter(models.Patient.id == vital.patient_id).first()
    if patient:
        is_critical = False
        message = ""
        severity = models.AlertSeverity.INFO
        
        if vital.oxygen_level < settings.VITAL_ALERT_O2_THRESHOLD:
            is_critical = True
            message = f"Critical O2 saturation: {vital.oxygen_level}% detected."
            severity = models.AlertSeverity.EMERGENCY
        elif vital.heart_rate < settings.VITAL_ALERT_HR_MIN or vital.heart_rate > settings.VITAL_ALERT_HR_MAX:
            is_critical = True
            message = f"Irregular heart rate: {vital.heart_rate} bpm detected."
            severity = models.AlertSeverity.EMERGENCY
            
        if is_critical:
            # Save Alert to DB
            db_alert = models.Alert(
                patient_id=vital.patient_id,
                message=message,
                severity=severity
            )
            db.add(db_alert)
            db.commit()
            
            # Send Mock SMS/External
            send_external_alert(patient.name, message)
            
            # Broadcast Alert via WS
            await manager.broadcast({
                "type": "EMERGENCY_ALERT",
                "patient_name": patient.name,
                "message": message,
                "severity": severity,
                "timestamp": datetime.utcnow().isoformat()
            })
            
    return db_vital

@router.websocket("/ws")
async def vitals_websocket(websocket: WebSocket):
    await manager.connect(websocket)
    try:
        while True:
            # We just wait for pings or keeping connection alive.
            # Real updates are pushed via manager.broadcast() in post_vital()
            data = await websocket.receive_text()
            # Handle client-specific requests if any...
    except WebSocketDisconnect:
        manager.disconnect(websocket)
