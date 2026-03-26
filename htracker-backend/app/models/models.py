from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, Enum, Boolean, Text
from sqlalchemy.orm import relationship
from datetime import datetime
import enum
from ..database.database import Base

class UserRole(str, enum.Enum):
    ADMIN = "admin"
    DOCTOR = "doctor"
    NURSE = "nurse"

class RoomStatus(str, enum.Enum):
    OCCUPIED = "occupied"
    FREE = "free"
    CLEANING = "cleaning"

class AlertSeverity(str, enum.Enum):
    EMERGENCY = "emergency" # Priority Red
    WARNING = "warning"     # Priority Orange
    INFO = "info"           # Priority Yellow

class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100))
    email = Column(String(100), unique=True, index=True)
    hashed_password = Column(String(255))
    role = Column(Enum(UserRole), default=UserRole.NURSE)
    initials = Column(String(10))
    hp_active = Column(Boolean, default=True)

class Patient(Base):
    __tablename__ = "patients"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100))
    age = Column(Integer)
    gender = Column(String(20))
    phone = Column(String(20))
    emergency_contact = Column(String(100), nullable=True)
    medical_conditions = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    vitals = relationship("Vital", back_populates="patient", cascade="all, delete-orphan")
    alerts = relationship("Alert", back_populates="patient", cascade="all, delete-orphan")
    room = relationship("Room", back_populates="patient", uselist=False)

class Vital(Base):
    __tablename__ = "vitals"
    id = Column(Integer, primary_key=True, index=True)
    patient_id = Column(Integer, ForeignKey("patients.id"))
    heart_rate = Column(Integer)
    oxygen_level = Column(Float)
    temperature = Column(Float)
    timestamp = Column(DateTime, default=datetime.utcnow)
    
    patient = relationship("Patient", back_populates="vitals")

class Room(Base):
    __tablename__ = "rooms"
    id = Column(Integer, primary_key=True, index=True)
    room_number = Column(String(20), unique=True)
    ward_name = Column(String(50)) # e.g. Cardiology, Neurology
    status = Column(Enum(RoomStatus), default=RoomStatus.FREE)
    patient_id = Column(Integer, ForeignKey("patients.id"), nullable=True)
    
    patient = relationship("Patient", back_populates="room")

class Alert(Base):
    __tablename__ = "alerts"
    id = Column(Integer, primary_key=True, index=True)
    patient_id = Column(Integer, ForeignKey("patients.id"))
    message = Column(Text)
    severity = Column(Enum(AlertSeverity), default=AlertSeverity.INFO)
    timestamp = Column(DateTime, default=datetime.utcnow)
    is_read = Column(Boolean, default=False)
    
    patient = relationship("Patient", back_populates="alerts")
