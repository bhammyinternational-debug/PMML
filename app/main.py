"""FastAPI application entry point."""
import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from .database import Base, engine
from .models import *
from .routers import (
    auth_router, admin_router, hierarchy_router, members_router,
    departments_router, assignments_router, status_router,
    groups_router, messages_router, search_router, announcements_router, files_router, phase3_router,
)
from .seed import seed_initial_data

# Create database tables
Base.metadata.create_all(bind=engine)
seed_initial_data()

app = FastAPI(
    title="Pakistan Markazi Muslim League Organizational Management",
    description="Secure, scalable organizational management and communication platform",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Routers already define their own /auth, /admin, etc. prefixes
app.include_router(auth_router, prefix="/api")
app.include_router(admin_router, prefix="/api")
app.include_router(hierarchy_router, prefix="/api")
app.include_router(members_router, prefix="/api")
app.include_router(departments_router, prefix="/api")
app.include_router(assignments_router, prefix="/api")
app.include_router(status_router, prefix="/api")
app.include_router(groups_router, prefix="/api")
app.include_router(messages_router, prefix="/api")
app.include_router(search_router, prefix="/api")
app.include_router(announcements_router, prefix="/api")
app.include_router(files_router, prefix="/api")
app.include_router(phase3_router, prefix="/api")

UPLOAD_DIR = "/tmp/uploads" if os.environ.get("VERCEL") else os.path.join(os.path.dirname(os.path.dirname(__file__)), "uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=UPLOAD_DIR), name="uploads")

# Serve frontend static files
FRONTEND_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "frontend")
if os.path.isdir(FRONTEND_DIR):
    app.mount("/css", StaticFiles(directory=os.path.join(FRONTEND_DIR, "css")), name="css")
    app.mount("/js", StaticFiles(directory=os.path.join(FRONTEND_DIR, "js")), name="js")

    @app.get("/")
    def serve_index():
        return FileResponse(os.path.join(FRONTEND_DIR, "index.html"))

    @app.get("/dashboard.html")
    def serve_dashboard():
        return FileResponse(os.path.join(FRONTEND_DIR, "dashboard.html"))