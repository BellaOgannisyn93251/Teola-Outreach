from sqlalchemy import text
from app.database import engine

try:
    with engine.connect() as connection:
        connection.execute(text("SELECT 1"))
    print("TEOLA OUTREACH: DATABASE CONNECTED")
except Exception as error:
    print("DATABASE CONNECTION ERROR")
    print(type(error).__name__)
    print(str(error))
