from app.database import engine, Base
from app import models

def init_database():
    Base.metadata.create_all(bind=engine)
    print("TEOLA OUTREACH: TABLES CREATED")

if __name__ == "__main__":
    init_database()
