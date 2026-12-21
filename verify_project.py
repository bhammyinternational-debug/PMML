import sys
import os

# Add the app directory to Python path
sys.path.insert(0, 'E:\\app')

try:
    # Test main app import
    from app.main import app
    print("✅ Successfully imported FastAPI app")

    # Test database initialization
    from app.database import Base, engine
    from app.models import Base as ModelBase

    # Check if all models can be imported
    from app.models import User, Role, GeographicUnit, Department, Member, Assignment, MemberCategory, GeographicUnit

    print("✅ All models imported successfully")
    print(f"   User: {User.__tablename__}")
    print(f"   Role: {Role.__tablename__}")
    print(f"   GeographicUnit: {GeographicUnit.__tablename__}")
    print(f"   Department: {Department.__tablename__}")
    print(f"   Member: {Member.__tablename__}")
    print(f"   Assignment: {Assignment.__tablename__}")
    print(f"   MemberCategory: {MemberCategory.__tablename__}")

    # Test database table creation
    Base.metadata.create_all(bind=engine)
    print("✅ Database tables created successfully")

    # Test database connection
    with engine.connect() as conn:
        result = conn.execute("SELECT 'Database connection successful'")
        print("✅ Database connection verified")

    print("\n🎉 PMML Project Structure Verification Complete!")
    print("All components are ready for development.")

except Exception as e:
    print(f"❌ Verification failed: {e}")
    import traceback
    traceback.print_exc()