"""Routers package."""
from .auth import router as auth_router
from .admin import router as admin_router
from .hierarchy import router as hierarchy_router
from .members import router as members_router
from .departments import router as departments_router
from .assignments import router as assignments_router
from .status import router as status_router
from .groups import router as groups_router
from .messages import router as messages_router
from .search import router as search_router
from .announcements import router as announcements_router
from .files import router as files_router
from .phase3 import router as phase3_router

__all__ = [
    "auth_router", "admin_router", "hierarchy_router", "members_router",
    "departments_router", "assignments_router", "status_router", "groups_router",
    "messages_router", "search_router", "announcements_router", "files_router", "phase3_router"
]
