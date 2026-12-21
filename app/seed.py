"""Seed initial data for PMML Organizational Management App."""
from sqlalchemy.orm import Session
from .database import SessionLocal
from .models import User, Member, GeographicUnit, Department, MemberCategory
from .auth import hash_password


def seed_initial_data(db: Session = None):
    close_db = False
    if db is None:
        db = SessionLocal()
        close_db = True

    try:
        # 1. Seed Central Admin user if not exists
        admin = db.query(User).filter(User.username == "admin").first()
        if not admin:
            admin = User(
                username="admin",
                password_hash=hash_password("admin123"),
                role="central",
                is_active=True,
            )
            db.add(admin)
            db.flush()

            admin_member = Member(
                user_id=admin.id,
                membership_number="PMML-CENTRAL-001",
                full_name_ur="مرکزی ایڈمنسٹریٹر",
                mobile="0300-0000001",
                status="Active",
            )
            db.add(admin_member)

        # 2. Seed Central Geographic Unit
        central_unit = db.query(GeographicUnit).filter(GeographicUnit.level == "central").first()
        if not central_unit:
            central_unit = GeographicUnit(
                name_ur="پاکستان مرکزی مسلم لیگ - مرکز",
                name_en="PMML Central Organization",
                level="central",
                is_active=True,
            )
            db.add(central_unit)

        # 3. Seed Initial Departments
        default_departments = [
            ("خدمتِ خلق", "Khidmat-e-Khalq"),
            ("مسلم یوتھ لیگ", "Muslim Youth League"),
            ("سیکیورٹی ڈیپارٹمنٹ", "Security Department"),
            ("پروفیشنلز ونگ", "Professionals Wing"),
            ("سٹوڈنٹس ونگ", "Students Wing"),
        ]
        for name_ur, name_en in default_departments:
            exists = db.query(Department).filter(Department.name_en == name_en).first()
            if not exists:
                db.add(Department(name_ur=name_ur, name_en=name_en, is_active=True))

        # 4. Seed Member Categories
        default_categories = [
            ("عہدیداران", "Office Holders", "باضابطہ تنظیمی عہدے رکھنے والے اراکین", True),
            ("کارکنان", "Workers", "تنظیم سے وابستہ کارکنان", True),
            ("ذمہ داران", "Responsible Persons", "قابلِ ترتیب ذمہ داران زمرہ", True),
            ("تنخواہ دار ملازمین", "Salaried Employees", "اختیاری تنخواہ دار ملازمین زمرہ", False),
        ]
        for name_ur, name_en, desc_ur, is_active in default_categories:
            exists = db.query(MemberCategory).filter(MemberCategory.name_en == name_en).first()
            if not exists:
                db.add(
                    MemberCategory(
                        name_ur=name_ur,
                        name_en=name_en,
                        description=desc_ur,
                        is_active=is_active,
                    )
                )

        db.commit()
    finally:
        if close_db:
            db.close()
