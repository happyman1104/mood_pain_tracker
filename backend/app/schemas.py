from pydantic import BaseModel
from typing import Optional
from datetime import datetime

# Schema untuk Input Log dari Pasien
class LogCreate(BaseModel):
    pain_level: int
    mood: str
    notes: Optional[str] = None

# Schema untuk Output Log (tampilan dashboard)
class LogResponse(LogCreate):
    id: int
    patient_id: int
    created_at: datetime
    patient_name: str  # Nanti kita join datanya
    is_handled: bool = False
    room_number: Optional[str] = None
    patient_diagnosis: Optional[str] = "-"
    patient_doctor: Optional[str] = "-"
    patient_age: Optional[int] = 0
    patient_gender: Optional[str] = "-"
    
    class Config:
        from_attributes = True