from fastapi import FastAPI
from pydantic import BaseModel
from fastapi.middleware.cors import CORSMiddleware
from typing import List

app = FastAPI()

# Enable CORS for frontend communication
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# In-memory database for patients
patients_db = [
    {"name": "Demo Patient", "age": 25, "ward": "General", "bed": "A-01", "condition": "stable"}
]

# Dummy settings data
settings_data = {
    "darkMode": False,
    "compactView": False,
    "highContrast": False,
    "fontSize": "large",
    "notifications": {
        "critical": True,
        "warning": True,
        "info": False
    }
}

class Patient(BaseModel):
    name: str
    age: int
    ward: str
    bed: str
    condition: str

@app.get("/patients")
def list_patients():
    return patients_db

@app.post("/patients")
def create_patient(patient: Patient):
    patients_db.append(patient.model_dump())
    return {"message": "Patient created successfully", "data": patient}

@app.get("/settings")
def get_settings():
    return settings_data

@app.get("/")
def read_root():
    return {"message": "HTRACKER Backend is Running", "status": "online"}
