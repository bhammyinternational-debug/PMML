PMML Organizational Management App
=================================

Stack:
- Backend: Python FastAPI + SQLAlchemy + SQLite
- Frontend: HTML5 + CSS3 (Urdu RTL, mobile-first) + Vanilla JS
- Auth: JWT-based sessions
- File storage: Local uploads folder

Root layout:
pmml-app/
├── app/
│   ├── __init__.py
│   ├── main.py                # FastAPI app entry point
│   ├── database.py            # SQLAlchemy engine & session
│   ├── models.py              # All DB models
│   ├── schemas.py             # Pydantic request/response schemas
│   ├── auth.py                # Password hashing, JWT, dependencies
│   ├── config.py              # Settings
│   ├── routers/
│   │   ├── __init__.py
│   │   ├── auth.py            # Login, register, password reset
│   │   ├── admin.py           # Central admin panel
│   │   ├── hierarchy.py       # Geographic units CRUD
│   │   ├── members.py         # Member registration & profiles
│   │   ├── departments.py     # Departments & wings
│   │   ├── assignments.py     # Organizational assignments
│   │   ├── status.py          # Freeze / unfreeze workflow
│   │   ├── announcements.py   # Announcements & notifications
│   │   ├── groups.py          # Group messaging
│   │   ├── messages.py        # Chat messages & media
│   │   ├── search.py          # Search & filters
│   │   ├── dashboard.py       # Role-based dashboards
│   │   └── settings.py        # Central admin settings
│   └── crud/                  # Business logic layer
│       ├── __init__.py
│       ├── base.py
│       ├── user.py
│       ├── member.py
│       ├── assignment.py
│       ├── department.py
│       ├── announcement.py
│       └── group.py
├── frontend/
│   ├── index.html             # Login page
│   ├── dashboard.html         # Role-based dashboard shell
│   ├── members.html           # Member management
│   ├── hierarchy.html         # Geographic units
│   ├── departments.html       # Department management
│   ├── groups.html            # Group list
│   ├── chat.html              # Group chat UI
│   ├── css/
│   │   ├── rtl.css            # Urdu RTL layout rules
│   │   ├── mobile.css         # Mobile-first responsive styles
│   │   └── theme.css          # Colors, typography
│   └── js/
│       ├── api.js             # Fetch wrapper with auth
│       ├── auth.js            # Login / token handling
│       ├── dashboard.js       # Dashboard logic
│       ├── members.js         # Member CRUD UI
│       ├── groups.js          # Group UI
│       └── chat.js            # Real-time-ish chat UI
├── uploads/                   # Profile photos, announcements, media
├── tests/                     # Pytest test suite
│   ├── __init__.py
│   ├── conftest.py            # Test DB fixtures
│   ├── test_auth.py
│   ├── test_hierarchy.py
│   ├── test_members.py
│   ├── test_departments.py
│   ├── test_assignments.py
│   ├── test_status.py
│   ├── test_announcements.py
│   ├── test_groups.py
│   └── test_search.py
├── alembic.ini                # DB migrations
├── alembic/
│   ├── env.py
│   ├── script.py.mako
│   └── versions/
├── requirements.txt
├── .env.example
├── README.md
└── run.py                     # Dev server launcher

Database models (SQLAlchemy):
- User: id, username, password_hash, role, province_id, division_id, district_id, tehsil_id, uc_id, ward_id, department_id, is_active, created_at
- Role: id, name, scope_level (central/province/division/district/tehsil/uc/ward/department), permissions (JSON)
- GeographicUnit: id, name_ur, name_en, level, parent_id, is_active, created_at
- Department: id, name_ur, name_en, description, is_active, created_at
- Member: id, membership_number, full_name_ur, mobile, profile_photo, registration_date, status, province_id...sector_id, occupation, skills, activities, responsibilities, created_at, updated_at
- MemberCategory: id, name_ur, name_en, description, is_configurable, is_active
- Assignment: id, member_id, category_id, position_ur, department_id, geographic_unit_id, start_date, end_date, is_primary, history
- MembershipStatusHistory: id, member_id, previous_status, new_status, reason, changed_by, changed_at, approval_chain
- Announcement: id, title_ur, content_ur, media_url, media_type, scope_level, scope_unit_id, department_id, pinned, created_by, created_at, event_date, location_ur
- AnnouncementRead: id, announcement_id, user_id, read_at
- Group: id, name_ur, description, photo_url, category_id, department_id, geographic_unit_id, created_by, created_at, is_active
- GroupMember: id, group_id, user_id, role (admin/member), joined_at
- Message: id, group_id, sender_id, content, media_url, media_type, reply_to_id, created_at, edited_at, deleted_at
- MessageReaction: id, message_id, user_id, emoji, created_at
- MessageMention: id, message_id, user_id
- MessagePin: id, message_id, pinned_by, pinned_at
- File: id, original_name, stored_path, mime_type, size, uploaded_by, uploaded_at
- AuditLog: id, actor_id, action, target_table, target_id, details, ip_address, created_at

Permission enforcement:
- All router dependencies check user.role ∩ user.geographic_scope ∩ resource scope before returning data.
- Freeze/unfreeze allowed only for District Leadership and above.
- Department head sees only own department within authorized geography.

Run:
1. python -m venv venv
2. venv\Scripts\activate  (Windows)  OR  source venv/bin/activate
3. pip install -r requirements.txt
4. python run.py
5. Open frontend/index.html

Tests:
pytest tests/
