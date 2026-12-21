"""Announcements and notifications routes."""
from datetime import datetime
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Announcement, AnnouncementRead, Assignment, User
from ..auth import get_current_user

router = APIRouter(prefix="/announcements", tags=["Announcements"])


class AnnouncementCreate(BaseModel):
    title_ur: str
    content_ur: str
    target_scope: str = "central"  # central, province, division, district, tehsil, department
    target_geographic_unit_id: Optional[int] = None
    target_department_id: Optional[int] = None
    event_date: Optional[str] = None
    meeting_location: Optional[str] = None
    is_pinned: bool = False


@router.get("/all")
def list_announcements(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """List announcements relevant to the current user's scope."""
    query = db.query(Announcement)
    if current_user.role != "central":
        # Scope filtering: central announcements + user's geographic/department assignments
        geo_ids = []
        dept_ids = []
        if current_user.member_profile:
            assignments = (
                db.query(Assignment)
                .filter(Assignment.member_id == current_user.member_profile.id)
                .all()
            )
            geo_ids = [a.geographic_unit_id for a in assignments if a.geographic_unit_id]
            dept_ids = [a.department_id for a in assignments if a.department_id]

        from sqlalchemy import or_
        filters = [Announcement.scope_level == "central"]
        if geo_ids:
            filters.append(Announcement.scope_unit_id.in_(geo_ids))
        if dept_ids:
            filters.append(Announcement.department_id.in_(dept_ids))
        query = query.filter(or_(*filters))

    announcements = query.order_by(Announcement.pinned.desc(), Announcement.created_at.desc()).all()

    read_ids = {
        r.announcement_id
        for r in db.query(AnnouncementRead).filter(AnnouncementRead.user_id == current_user.id).all()
    }

    return [
        {
            "id": a.id,
            "title_ur": a.title_ur,
            "content_ur": a.content_ur,
            "target_scope": a.scope_level,
            "target_geographic_unit_id": a.scope_unit_id,
            "target_department_id": a.department_id,
            "event_date": a.event_date.isoformat() if a.event_date else None,
            "meeting_location": a.location_ur,
            "is_pinned": a.pinned,
            "is_read": a.id in read_ids,
            "created_at": a.created_at.isoformat() if a.created_at else None,
        }
        for a in announcements
    ]


@router.post("/create", status_code=status.HTTP_201_CREATED)
def create_announcement(
    payload: AnnouncementCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Publish a new announcement (authorized officials only)."""
    if current_user.role == "other":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only authorized officials can publish announcements",
        )

    parsed_date = None
    if payload.event_date:
        try:
            parsed_date = datetime.fromisoformat(payload.event_date)
        except ValueError:
            parsed_date = None

    ann = Announcement(
        title_ur=payload.title_ur,
        content_ur=payload.content_ur,
        created_by=current_user.id,
        scope_level=payload.target_scope,
        scope_unit_id=payload.target_geographic_unit_id,
        department_id=payload.target_department_id,
        event_date=parsed_date,
        location_ur=payload.meeting_location,
        pinned=payload.is_pinned,
    )
    db.add(ann)
    db.commit()
    db.refresh(ann)
    return {"id": ann.id, "message": "اعلان کامیابی سے شائع کر دیا گیا"}


@router.post("/{announcement_id}/read")
def mark_announcement_read(
    announcement_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Mark an announcement as read by the current user."""
    existing = (
        db.query(AnnouncementRead)
        .filter(
            AnnouncementRead.announcement_id == announcement_id,
            AnnouncementRead.user_id == current_user.id,
        )
        .first()
    )
    if not existing:
        db.add(AnnouncementRead(announcement_id=announcement_id, user_id=current_user.id))
        db.commit()
    return {"status": "read"}
