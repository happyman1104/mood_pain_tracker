# backend/app/create_user.py

# PERBAIKAN: Import semuanya dari app.main karena kita menggabungkan kode di sana
from app.main import SessionLocal, engine, Base, Nurse, pwd_context
from sqlalchemy import text

def create_admin_user():
    db = SessionLocal()
    
    print("--- Memulai Pembuatan User Admin ---")
    
    username = "admin"
    password = "password123"
    
    # 1. Cek apakah user sudah ada
    # Menggunakan try-except untuk menghindari error jika tabel belum siap
    try:
        existing_user = db.query(Nurse).filter(Nurse.username == username).first()
        
        # 2. Hash Password (Enkripsi)
        hashed_password = pwd_context.hash(password)
        
        if existing_user:
            print(f"User '{username}' sudah ada. Mengupdate password...")
            existing_user.password_hash = hashed_password
        else:
            print(f"Membuat user baru: '{username}'...")
            new_nurse = Nurse(username=username, password_hash=hashed_password)
            db.add(new_nurse)
        
        db.commit()
        print("✅ SUKSES! User admin berhasil dibuat/diupdate.")
        print(f"Username: {username}")
        print(f"Password: {password}")
        
    except Exception as e:
        print(f"❌ Terjadi kesalahan: {e}")
        db.rollback()
    finally:
        db.close()

if __name__ == "__main__":
    # Pastikan tabel dibuat dulu (jika belum ada)
    Base.metadata.create_all(bind=engine)
    create_admin_user()