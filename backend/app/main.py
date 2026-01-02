import uuid
import os
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill
from io import BytesIO
from fastapi.responses import StreamingResponse
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from .models import Patient, PatientLog
from fastapi import FastAPI, HTTPException, Depends, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime, timedelta
from . import schemas

# Security Libs
from passlib.context import CryptContext
from jose import JWTError, jwt

# --- 1. SETUP DATABASE (SQLAlchemy) ---
from sqlalchemy import create_engine, Column, Integer, String, Text, DateTime, ForeignKey, Boolean
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session, relationship
from sqlalchemy.sql import func

# Konfigurasi Database
#SQLALCHEMY_DATABASE_URL = "mysql+pymysql://root:@localhost/db_mood_pain_tracker"
SQLALCHEMY_DATABASE_URL = "mysql+pymysql://avnadmin:AVNS_rZISCm-1HjLTKRO745D@mood-pain-tracker-bayuardy623-a5e8.l.aivencloud.com:21243/defaultdb"

engine = create_engine(SQLALCHEMY_DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# --- 2. CONFIG SECURITY ---
SECRET_KEY = "rahasia_super_kunci_jangan_disebar"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24 

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/token")

# --- 3. MODELS ---
class Nurse(Base):
    __tablename__ = "nurses"
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, index=True)
    password_hash = Column(String(255))
    full_name = Column(String(100))

class Patient(Base):
    __tablename__ = "patients"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100))
    room_number = Column(String(20))
    diagnosis = Column(String(100))
    doctor_name = Column(String(100))
    age = Column(Integer)
    gender = Column(String(10)) 
    qr_token = Column(String(100), unique=True, index=True, default=lambda: str(uuid.uuid4()))
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    logs = relationship("PatientLog", back_populates="patient")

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

Base.metadata.create_all(bind=engine)

# --- 4. SCHEMAS ---
class PatientCreate(BaseModel):
    name: str
    room_number: str
    diagnosis: str
    doctor_name: str
    age: int
    gender: str

class NurseRegister(BaseModel):
    username: str
    password: str
    full_name: str

class LogInput(BaseModel):
    pain_level: int
    mood: str
    notes: Optional[str] = None

# --- 5. FUNGSI KEAMANAN ---
def verify_password(plain_password, hashed_password):
    return pwd_context.verify(plain_password, hashed_password)

def create_access_token(data: dict):
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Token tidak valid atau sudah kadaluarsa",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username: str = payload.get("sub")
        if username is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception
    
    user = db.query(Nurse).filter(Nurse.username == username).first()
    if user is None:
        raise credentials_exception
    return user

# --- 6. API SETUP ---
app = FastAPI(title="Mood and Pain Tracker API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], 
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- 7. ROUTES ---

@app.post("/api/token", tags=["Auth"])
def login_for_access_token(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = db.query(Nurse).filter(Nurse.username == form_data.username).first()
    if not user or not verify_password(form_data.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Username atau Password salah",
            headers={"WWW-Authenticate": "Bearer"},
        )
    access_token = create_access_token(data={"sub": user.username})
    return {"access_token": access_token, "token_type": "bearer"}

@app.post("/api/register", tags=["Auth"])
def register_nurse(user: NurseRegister, db: Session = Depends(get_db)):
    existing_user = db.query(Nurse).filter(Nurse.username == user.username).first()
    if existing_user:
        raise HTTPException(status_code=400, detail="Username sudah terdaftar!")
    hashed_password = pwd_context.hash(user.password)
    new_nurse = Nurse(username=user.username, password_hash=hashed_password, full_name=user.full_name)
    db.add(new_nurse)
    db.commit()
    db.refresh(new_nurse)
    return {"message": "Akun berhasil dibuat"}

@app.post("/api/patients", tags=["Admin"])
def create_patient(patient: PatientCreate, db: Session = Depends(get_db), current_user: Nurse = Depends(get_current_user)):
    db_patient = Patient(
        name=patient.name, room_number=patient.room_number, diagnosis=patient.diagnosis,
        doctor_name=patient.doctor_name, age=patient.age, gender=patient.gender
    )
    db.add(db_patient)
    db.commit()
    db.refresh(db_patient)
    
    # --- [UPDATE PENTING UNTUK NGROK] ---
    # Gunakan path relatif ("/patient/...") agar otomatis mengikuti domain Ngrok
    qr_url = f"/patient/{db_patient.qr_token}"
    
    return {"message": "Pasien terdaftar", "qr_url": qr_url, "data": db_patient}

@app.get("/api/dashboard/logs", response_model=List[schemas.LogResponse])
def get_recent_logs(db: Session = Depends(get_db), current_user: Nurse = Depends(get_current_user)):
    logs = db.query(PatientLog).order_by(PatientLog.created_at.desc()).limit(50).all()
    results = []
    for log in logs:
        results.append({
            "id": log.id,
            "patient_id": log.patient_id,
            "patient_diagnosis": log.patient.diagnosis if log.patient else "-",
            "patient_doctor": log.patient.doctor_name if log.patient else "-",
            "patient_age": log.patient.age if log.patient else 0,
            "patient_gender": log.patient.gender if log.patient else "-",
            "pain_level": log.pain_level,
            "mood": log.mood,
            "notes": log.notes,
            "created_at": log.created_at,
            "patient_name": log.patient.name if log.patient else "Tanpa Nama",
            "room_number": log.patient.room_number if log.patient else "-",
            "is_handled": log.is_handled,
        })
    return results

@app.get("/api/auth/verify/{token}", tags=["Patient"])
def verify_token(token: str, db: Session = Depends(get_db)):
    patient = db.query(Patient).filter(Patient.qr_token == token, Patient.is_active == True).first()
    if not patient:
        raise HTTPException(status_code=404, detail="QR Code tidak valid")
    return {"valid": True, "patient_id": patient.id, "name": patient.name}

@app.post("/api/logs/{token}", tags=["Patient"])
def submit_log(token: str, log_data: LogInput, db: Session = Depends(get_db)):
    patient = db.query(Patient).filter(Patient.qr_token == token).first()
    if not patient:
        raise HTTPException(status_code=404, detail="Pasien tidak ditemukan")
    new_log = PatientLog(patient_id=patient.id, pain_level=log_data.pain_level, mood=log_data.mood, notes=log_data.notes)
    db.add(new_log)
    db.commit()
    db.refresh(new_log)
    return {"message": "Laporan berhasil dikirim", "log_id": new_log.id}

@app.get("/api/logs/{log_id}/status", tags=["Patient"])
def check_log_status(log_id: int, db: Session = Depends(get_db)):
    log = db.query(PatientLog).filter(PatientLog.id == log_id).first()
    if not log:
        raise HTTPException(status_code=404, detail="Log tidak ditemukan")
    return {"is_handled": log.is_handled}

@app.put("/api/logs/{log_id}/handle") 
def handle_log(log_id: int, db: Session = Depends(get_db)):
    log = db.query(PatientLog).filter(PatientLog.id == log_id).first()
    if not log:
        raise HTTPException(status_code=404, detail="Log not found")
    log.is_handled = True
    db.commit()
    return {"message": "Log handled successfully"}

@app.delete("/api/patients/{patient_id}", tags=["Admin"])
def delete_patient(patient_id: int, db: Session = Depends(get_db), current_user: Nurse = Depends(get_current_user)):
    patient = db.query(Patient).filter(Patient.id == patient_id).first()
    if not patient:
        raise HTTPException(status_code=404, detail="Pasien tidak ditemukan")
    db.query(PatientLog).filter(PatientLog.patient_id == patient_id).delete()
    db.delete(patient)
    db.commit()
    return {"message": "Pasien berhasil dipulangkan (Data dihapus)"}

@app.get("/api/patients/{patient_id}/history", tags=["Doctor"])
def get_patient_history(patient_id: int, db: Session = Depends(get_db), current_user: Nurse = Depends(get_current_user)):
    logs = db.query(PatientLog).filter(PatientLog.patient_id == patient_id).order_by(PatientLog.created_at.asc()).all()
    return logs

@app.get("/api/export/xlsx", tags=["Admin"])
def export_logs_xlsx(db: Session = Depends(get_db), current_user: Nurse = Depends(get_current_user)):
    logs = db.query(PatientLog).order_by(PatientLog.created_at.desc()).all()
    wb = Workbook()
    ws = wb.active
    ws.title = "Laporan Medis"
    headers = ["ID Log", "Waktu", "Nama Pasien", "Kamar", "Nyeri (0-10)", "Mood", "Catatan", "Status"]
    ws.append(headers)
    header_font = Font(bold=True, color="FFFFFF")
    header_fill = PatternFill(start_color="4F81BD", end_color="4F81BD", fill_type="solid")
    for cell in ws[1]:
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal="center")
    for log in logs:
        waktu = log.created_at.strftime("%Y-%m-%d %H:%M")
        status = "Selesai" if log.is_handled else "Belum"
        nama_pasien = log.patient.name if log.patient else "Hapus"
        kamar = log.patient.room_number if log.patient else "-"
        ws.append([log.id, waktu, nama_pasien, kamar, log.pain_level, log.mood, log.notes, status])
    for column_cells in ws.columns:
        length = max(len(str(cell.value)) for cell in column_cells)
        ws.column_dimensions[column_cells[0].column_letter].width = length + 2
    stream = BytesIO()
    wb.save(stream)
    stream.seek(0)
    response = StreamingResponse(iter([stream.getvalue()]), media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    response.headers["Content-Disposition"] = "attachment; filename=Laporan_Medis_Rapi.xlsx"
    return response

# --- 8. [TAMBAHAN KHUSUS] INTEGRASI VUE FRONTEND ---
# (Kode ini yang membuat Ngrok bisa menampilkan website Anda)
# 1. Tentukan path folder 'dist/assets'
current_file_path = os.path.abspath(__file__)
current_directory = os.path.dirname(current_file_path)
dist_directory = os.path.join(current_directory, "dist")
assets_directory = os.path.join(dist_directory, "assets")

# 2. Cek apakah folder 'dist/assets' benar-benar ada?
if os.path.exists(assets_directory):
    # Jika ada, pasang folder assets
    app.mount("/assets", StaticFiles(directory=assets_directory), name="assets")
else:
    print(f"⚠️ PERINGATAN KERAS: Folder tidak ditemukan di: {assets_directory}")
    print("👉 Pastikan Anda sudah copy folder 'dist' ke dalam folder 'app' (sebelahan dengan main.py)")

# 3. Catch-All Route (SPA Routing)
@app.get("/{full_path:path}")
async def serve_vue_app(full_path: str):
    # Jangan tangkap request API
    if full_path.startswith("api"):
        raise HTTPException(status_code=404, detail="Not Found")
    
    # Cek file statis lain (favicon, logo, dll)
    file_path = os.path.join(dist_directory, full_path)
    if os.path.exists(file_path) and os.path.isfile(file_path):
        return FileResponse(file_path)
        
    # Default: Return index.html
    index_path = os.path.join(dist_directory, "index.html")
    if os.path.exists(index_path):
        return FileResponse(index_path)
    else:
        return f"ERROR: File 'index.html' tidak ditemukan di {dist_directory}. Silakan cek folder dist."