from pydantic import BaseModel, EmailStr, Field
from typing import Optional, List
from datetime import datetime
import enum

# Enums (matching models)
class UserRole(str, enum.Enum):
    ADMIN = "admin"
    DOCTOR = "doctor"
    NURSE = "nurse"

class RoomStatus(str, enum.Enum):
    OCCUPIED = "occupied"
    FREE = "free"
    CLEANING = "cleaning"

class AlertSeverity(str, enum.Enum):
    EMERGENCY = "emergency"
    WARNING = "warning"
    INFO = "info"

# Shared Schemas
class BaseSchema(BaseModel):
    class Config:
        from_attributes = True

# Auth
class UserLogin(BaseModel):
    email: EmailStr
    password: str

class UserCreate(BaseModel):
    name: str
    email: EmailStr
    password: str
    role: UserRole = UserRole.NURSE
    initials: Optional[str] = None

class Token(BaseModel):
    access_token: str
    token_type: str
    user_name: str
    user_initials: str
    user_role: str

# Patients
class PatientBase(BaseSchema):
    name: str
    age: int
    gender: str
    phone: str
    emergency_contact: Optional[str] = None
    medical_conditions: Optional[str] = None

class PatientCreate(PatientBase):
    pass

class Patient(PatientBase):
    id: int
    created_at: datetime

# Vitals
class VitalBase(BaseSchema):
    heart_rate: int
    oxygen_level: float
    temperature: float

class VitalCreate(VitalBase):
    patient_id: int

class Vital(VitalBase):
    id: int
    patient_id: int
    timestamp: datetime

# Rooms
class RoomBase(BaseSchema):
    room_number: str
    ward_name: str
    status: RoomStatus

class Room(RoomBase):
    id: int
    patient_id: Optional[int] = None

class RoomAssign(BaseModel):
    room_id: int
    patient_id: int

# Alerts
class AlertBase(BaseSchema):
    patient_id: int
    message: str
    severity: AlertSeverity

class AlertCreate(AlertBase):
    pass

class Alert(AlertBase):
    id: int
    timestamp: datetime
    is_read: bool

# Dashboard Summary
class DashboardStats(BaseModel):
    total_patients: int
    active_alerts: int
    available_beds: int
    occupancy_rate: float
