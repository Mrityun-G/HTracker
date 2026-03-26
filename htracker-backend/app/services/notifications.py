from typing import List, Dict
from fastapi import WebSocket
import json

class ConnectionManager:
    def __init__(self):
        # active_connections[patient_id] = list of websockets
        # or grouped by dashboard
        self.active_connections: List[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket):
        self.active_connections.remove(websocket)

    async def send_personal_message(self, message: str, websocket: WebSocket):
        await websocket.send_text(message)

    async def broadcast(self, message: dict):
        for connection in self.active_connections:
            try:
                await connection.send_json(message)
            except Exception as e:
                # Handle disconnected or stale sockets
                pass

manager = ConnectionManager()

# Mock alert send (Twilio/Email logic here)
def send_external_alert(patient_name: str, message: str):
    print(f"!!! MOCK ALERT SENT FOR {patient_name} !!! - {message}")
    # Here you'd use Twilio API or SMTP
    return True
