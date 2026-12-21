import sys
sys.path.insert(0, 'E:\\app')

try:
    from app.models import Base, User, Role, GeographicUnit, Department, Member, Assignment, MemberCategory, Assignment
    print("✅ Successfully imported all models")
    print(f"Base: {Base}")
    print(f"User: {User.__tablename__}")
    print(f"Role: {Role.__tablename__}")
    print(f"GeographicUnit: {GeographicUnit.__tablename__}")
    print(f"Department: {Department.__tablename__}")
    print(f"Member: {Member.__tablename__}")
    print(f"Assignment: {Assignment.__tablename__}")
    print(f"MemberCategory: {MemberCategory.__tablename__}")
except Exception as e:
    print(f"❌ Import error: {e}")
    import traceback
    traceback.print_exc()