"""Initialize database: create all tables."""
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.database import Base, engine

engine = create_engine("sqlite:///./pmml.db", connect_args={"check_same_thread": False})

# Create all tables
Base.metadata.create_all(bind=engine)

print("✅ Database tables created successfully at ./pmml.db")
