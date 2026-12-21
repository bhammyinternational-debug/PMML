# PMML Organizational Management App

A secure, mobile-first, Urdu (RTL) organizational management and communication platform for Pakistan Markazi Muslim League (PMML).

## Tech Stack
- **Backend**: Python FastAPI, SQLAlchemy, SQLite
- **Frontend**: HTML/CSS/JS (Urdu RTL, mobile-first)
- **Auth**: JWT (OAuth2 password flow)
- **Hashing**: bcrypt via passlib

## Setup

```bash
pip install -r requirements.txt
python run.py
```

Then open `http://localhost:8000` — the frontend login page is at `frontend/index.html`.

## Features (Phase 1 implemented so far)
- User registration / login / JWT auth
- Central Admin panel (user management, department creation, hierarchy view)
- Basic database models: users, roles, geographic units, departments, members, assignments, member categories, membership status history, announcements (read tracking), groups, group members, messages, reactions, mentions, pins, files, audit logs.

## Next steps
Phase 1 remaining: hierarchy CRUD, member approval flow, freeze/unfreeze, department management, search, dashboards, and Phase 2: announcements with media, group chat with media/threads.

## Tests
```bash
pytest
```
