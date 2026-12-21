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

    # Test CRUD operations
    from app.crud.base import CRUDMember, CRUDAssignment

    # Test member creation
    with engine.connect() as conn:
        with engine.begin() as trans:
            # Create a test member
            test_member = CRUDMember.create_member(
                db=conn,
                user_id=1,
                membership_number="PMML-TEST-001",
                full_name_ur="نام تست عضو",
                mobile="03001234567",
                province_id=1,
                division_id=1,
                district_id=1,
                tehsil_id=1,
                uc_id=1,
                ward_id=1,
                sector_id=1,
                occupation="کارمند",
                skills='{"writing": 5, "public speaking": 3}',
                activities="فعال در انجمن",
                responsibilities="مسئول امور عمومی",
                status="Active"
            )
            print("✅ Member creation test passed")

            # Test assignment creation
            assignment = CRUDAssignment.create_assignment(
                db=conn,
                member_id=test_member.id,
                department_id=1,
                geographic_unit_id=1,
                position_ur="عضو انجمن",
                is_primary=True
            )
            print("✅ Assignment creation test passed")

            # Test status change
            history = CRUDMember.update_status(
                db=conn,
                db_obj=test_member,
                new_status="Frozen",
                reason="موقتین معطل"
            )
            print("✅ Status change test passed")

    print("\n🎉 PMML Project Structure Verification Complete!")
    print("All components are ready for development.")
    print("\nNext steps:")
    print("1. Run the application with 'python run.py'")
    print("2. Open http://localhost:8000 in your browser")
    print("3. Complete the frontend implementation")
    print("4. Implement remaining CRUD operations")

except Exception as e:
    print(f"❌ Verification failed: {e}")
    import traceback
    traceback.print_exc()