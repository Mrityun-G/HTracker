# HTRACKER Backend System

A high-performance FastAPI backend for healthcare monitoring, alerts, and bed management.

## 🚀 Features

- **Auth**: JWT with role-based access control (Admin, Doctor, Nurse)
- **Monitoring**: Real-time vital tracking (O2, Heart Rate) via WebSockets
- **Alerts**: Automated emergency alert triggers (Threshold: O2 < 90, HR < 50)
- **Logistics**: Bed allocation and room status tracking
- **ORMs**: SQLAlchemy 2.0 with modular structure

---

## 🛠 Setup

### 1. Installation
```bash
pip install -r requirements.txt
```

### 2. Run Server
```bash
python run_server.py
```
Server runs on **http://localhost:8000**
Interactive Docs: **http://localhost:8000/docs**

---

## 📑 Core API Endpoints

### Authentication
- `POST /auth/login` - Get JWT. Credentials: `demo@htracker.com` / `demo123`
- `POST /auth/register` - Register a new staff member

### Patient Management
- `GET /patients` - List all patients
- `POST /patients` - Register a new patient
- `GET /patients/{id}/profile` - Full profile with vitals history

### Vitals & Monitoring
- `POST /vitals` - Record new patient vitals (Triggers automated alerts)
- `WS /vitals/ws` - WebSocket for live dashboard updates

### Bed Management
- `GET /rooms` - See all hospital rooms/wards
- `POST /rooms/assign` - Assign a patient to a free room
- `POST /rooms/release/{id}` - Discharge patient (Sets room to 'cleaning')

---

## 🧪 Sample Request (Post Vital)

```bash
curl -X 'POST' \
  'http://localhost:8000/vitals/' \
  -H 'accept: application/json' \
  -H 'Content-Type: application/json' \
  -d '{
  "patient_id": 1,
  "heart_rate": 45,
  "oxygen_level": 89,
  "temperature": 98.6
}'
```
*Triggers an emergency alert: O2 below 90.*
