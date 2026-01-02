from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker

# Format: mysql+pymysql://user:password@host/db_name
SQLALCHEMY_DATABASE_URL = "mysql+pymysql://root:@localhost/db_mood_pain_tracker"

engine = create_engine(SQLALCHEMY_DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()

# Dependency untuk inject DB ke setiap request
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()