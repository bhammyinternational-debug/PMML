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
        seed_pakistan_hierarchy(db)
        db.commit()
    finally:
        if close_db:
            db.close()



def seed_pakistan_hierarchy(db: Session):
    """Seed Pakistan provinces, major districts, tehsils, and numbered UCs with parent_id links."""
    central = db.query(GeographicUnit).filter(GeographicUnit.level == "central").first()
    central_id = central.id if central else None

    def get_or_create(name_ur, name_en, level, parent_id):
        unit = db.query(GeographicUnit).filter(
            GeographicUnit.name_ur == name_ur,
            GeographicUnit.level == level,
            GeographicUnit.parent_id == parent_id,
        ).first()
        if not unit:
            unit = GeographicUnit(name_ur=name_ur, name_en=name_en, level=level, parent_id=parent_id, is_active=True)
            db.add(unit)
            db.flush()
        return unit

    data = {
        ("پنجاب", "Punjab"): {
            ("لاہور", "Lahore"): ["لاہور سٹی", "ماڈل ٹاؤن", "لاہور کینٹ", "شالیمار", "رائیونڈ"],
            ("راولپنڈی", "Rawalpindi"): ["راولپنڈی", "ٹیکسلا", "گوجر خان", "مری", "کہوٹہ"],
            ("فیصل آباد", "Faisalabad"): ["فیصل آباد سٹی", "جڑانوالہ", "سمندری", "تاندلیانوالہ"],
            ("ملتان", "Multan"): ["ملتان سٹی", "ملتان صدر", "شجاع آباد", "جلالپور پیر والا"],
            ("گوجرانوالہ", "Gujranwala"): ["گوجرانوالہ سٹی", "وزیرآباد", "کامونکی", "نوشہرہ ورکاں"],
            ("سیالکوٹ", "Sialkot"): ["سیالکوٹ", "ڈسکہ", "پسرور", "سمبڑیال"],
            ("بہاولپور", "Bahawalpur"): ["بہاولپور سٹی", "احمد پور شرقیہ", "حاصل پور", "یزمان"],
        },
        ("سندھ", "Sindh"): {
            ("کراچی", "Karachi"): ["گلشن اقبال", "نارتھ ناظم آباد", "کورنگی", "ملیر", "صدر"],
            ("حیدرآباد", "Hyderabad"): ["حیدرآباد سٹی", "لطیف آباد", "قاسم آباد"],
            ("سکھر", "Sukkur"): ["سکھر سٹی", "روہڑی", "پنو عاقل"],
            ("لاڑکانہ", "Larkana"): ["لاڑکانہ", "رتوڈیرو", "ڈوکری"],
        },
        ("خیبر پختونخوا", "Khyber Pakhtunkhwa"): {
            ("پشاور", "Peshawar"): ["پشاور سٹی", "حیات آباد", "متنی"],
            ("مردان", "Mardan"): ["مردان", "تخت بھائی", "کاٹلنگ"],
            ("ایبٹ آباد", "Abbottabad"): ["ایبٹ آباد", "حویلیاں"],
            ("سوات", "Swat"): ["مینگورہ", "مٹہ", "بحرین"],
        },
        ("بلوچستان", "Balochistan"): {
            ("کوئٹہ", "Quetta"): ["کوئٹہ سٹی", "سریاب", "کچلاک"],
            ("گوادر", "Gwadar"): ["گوادر", "پسنی", "اورماڑہ"],
            ("خضدار", "Khuzdar"): ["خضدار", "وڈھ"],
        },
        ("اسلام آباد", "Islamabad"): {
            ("اسلام آباد", "Islamabad"): ["اسلام آباد شہری", "اسلام آباد دیہی"],
        },
        ("آزاد جموں و کشمیر", "Azad Kashmir"): {
            ("مظفرآباد", "Muzaffarabad"): ["مظفرآباد", "پٹہکہ"],
            ("میرپور", "Mirpur"): ["میرپور", "ڈڈیال"],
        },
        ("گلگت بلتستان", "Gilgit-Baltistan"): {
            ("گلگت", "Gilgit"): ["گلگت", "دنیور"],
            ("سکردو", "Skardu"): ["سکردو", "شگر"],
        },
    }

    for (prov_ur, prov_en), districts in data.items():
        p = get_or_create(prov_ur, prov_en, "province", central_id)
        for (dist_ur, dist_en), tehsils in districts.items():
            d = get_or_create(dist_ur, dist_en, "district", p.id)
            for teh_ur in tehsils:
                t = get_or_create(teh_ur, teh_ur, "tehsil", d.id)
                # Seed 3 numbered UCs per tehsil if none exist yet
                existing_uc = db.query(GeographicUnit).filter(
                    GeographicUnit.level == "uc", GeographicUnit.parent_id == t.id
                ).first()
                if not existing_uc:
                    for i in range(1, 4):
                        get_or_create(f"UC-{i} ({teh_ur})", f"UC-{i} {teh_ur}", "uc", t.id)
