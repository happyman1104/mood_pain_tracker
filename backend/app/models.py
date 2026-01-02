from sqlalchemy.orm import relationship
from sqlalchemy import Column, Integer, String, Boolean, ForeignKey, Text, DateTime
from sqlalchemy.sql import func
from .database import Base

class Patient(Base):
    __tablename__ = "patients"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100))
    room_number = Column(String(20))
    qr_token = Column(String(100), unique=True, index=True)
    is_active = Column(Boolean, default=True)
    admission_date = Column(DateTime(timezone=True), server_default=func.now())

class PatientLog(Base):
    __tablename__ = "patient_logs"
    id = Column(Integer, primary_key=True, index=True)
    patient_id = Column(Integer, ForeignKey("patients.id"))
    pain_level = Column(Integer)
    mood = Column(String(50))
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    is_handled = Column(Boolean, default=False)
    patient = relationship("Patient", back_populates="logs")
