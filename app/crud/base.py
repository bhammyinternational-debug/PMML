"""Base CRUD operations for PMML app."""
from datetime import datetime
from typing import Optional, List, Dict, Any
from fastapi import HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import or_, and_

from ..models import (
    User, Role, GeographicUnit, Department, Member, MemberCategory,
    Assignment, MembershipStatusHistory, Announcement, AnnouncementRead,
    Group, GroupMember, Message, MessageReaction, MessageMention, MessagePin,
    MessageFile, File, AuditLog
)


class CRUDBase:
    """Base class with common operations."""

    @staticmethod
    def create(db: Session, model: Any, **kwargs) -> Any:
        """Create a new record."""
        db_obj = model(**kwargs)
        db.add(db_obj)
        db.commit()
        db.refresh(db_obj)
        return db_obj

    @staticmethod
    def get(db: Session, model: Any, id: int) -> Any:
        """Get a single record by ID."""
        return db.query(model).filter(model.id == id).first()

    @staticmethod
    def get_multi(db: Session, model: Any, skip: int = 0, limit: int = 100) -> List[Any]:
        """Get multiple records with pagination."""
        return db.query(model).offset(skip).limit(limit).all()

    @staticmethod
    def update(db: Session, db_obj: Any, **kwargs) -> Any:
        """Update an existing record."""
        for key, value in kwargs.items():
            if hasattr(db_obj, key):
                setattr(db_obj, key, value)
        db.commit()
        db.refresh(db_obj)
        return db_obj

    @staticmethod
    def delete(db: Session, db_obj: Any) -> Any:
        """Delete a record."""
        db.delete(db_obj)
        db.commit()
        return db_obj


# ============================================
# User CRUD
# ============================================

class CRUDUser:
    @staticmethod
    def get_by_username(db: Session, username: str) -> Optional[User]:
        """Get user by username."""
        return db.query(User).filter(User.username == username).first()

    @staticmethod
    def get_by_id(db: Session, user_id: int) -> Optional[User]:
        """Get user by ID."""
        return db.query(User).filter(User.id == user_id).first()

    @staticmethod
    def create(db: Session, **kwargs) -> User:
        """Create a new user."""
        from ..auth import hash_password
        kwargs.setdefault("password_hash", hash_password(kwargs.get("password", "")))
        return CRUDBase.create(db, User, **kwargs)

    @staticmethod
    def update(db: Session, db_obj: User, **kwargs) -> User:
        """Update user."""
        return CRUDBase.update(db, db_obj, **kwargs)

    @staticmethod
    def deactivate(db: Session, db_obj: User) -> User:
        """Deactivate user account."""
        db_obj.is_active = False
        db.commit()
        db.refresh(db_obj)
        return db_obj

    @staticmethod
    def activate(db: Session, db_obj: User) -> User:
        """Activate user account."""
        db_obj.is_active = True
        db.commit()
        db.refresh(db_obj)
        return db_obj


# ============================================
# GeographicUnit CRUD
# ============================================

class CRUDGeographicUnit:
    @staticmethod
    def get_by_level(db: Session, level: str) -> List[GeographicUnit]:
        """Get all units at a specific level."""
        return db.query(GeographicUnit).filter(GeographicUnit.level == level).all()

    @staticmethod
    def get_by_parent(db: Session, parent_id: int) -> List[GeographicUnit]:
        """Get all child units of a parent."""
        return db.query(GeographicUnit).filter(GeographicUnit.parent_id == parent_id).all()

    @staticmethod
    def get_hierarchy_path(db: Session, unit_id: int) -> List[GeographicUnit]:
        """Get the path from root to a specific unit."""
        path = []
        current = db.query(GeographicUnit).filter(GeographicUnit.id == unit_id).first()
        while current:
            path.append(current)
            current = db.query(GeographicUnit).filter(GeographicUnit.id == current.parent_id).first() if current.parent_id else None
        return list(reversed(path))

    @staticmethod
    def create_unit(db: Session, **kwargs) -> GeographicUnit:
        """Create a new geographic unit."""
        return CRUDBase.create(db, GeographicUnit, **kwargs)

    @staticmethod
    def update_unit(db: Session, db_obj: GeographicUnit, **kwargs) -> GeographicUnit:
        """Update a geographic unit."""
        return CRUDBase.update(db, db_obj, **kwargs)

    @staticmethod
    def deactivate_unit(db: Session, db_obj: GeographicUnit) -> GeographicUnit:
        """Deactivate a geographic unit."""
        db_obj.is_active = False
        db.commit()
        db.refresh(db_obj)
        return db_obj


# ============================================
# Department CRUD
# ============================================

class CRUDDepartment:
    @staticmethod
    def get_by_name(db: Session, name_ur: str) -> Optional[Department]:
        """Get department by Urdu name."""
        return db.query(Department).filter(Department.name_ur == name_ur).first()

    @staticmethod
    def get_all_active(db: Session) -> List[Department]:
        """Get all active departments."""
        return db.query(Department).filter(Department.is_active == True).all()

    @staticmethod
    def create_department(db: Session, **kwargs) -> Department:
        """Create a new department."""
        return CRUDBase.create(db, Department, **kwargs)

    @staticmethod
    def update_department(db: Session, db_obj: Department, **kwargs) -> Department:
        """Update a department."""
        return CRUDBase.update(db, db_obj, **kwargs)


# ============================================
# Member Category CRUD
# ============================================

class CRUDMemberCategory:
    @staticmethod
    def get_by_name(db: Session, name_ur: str) -> Optional[MemberCategory]:
        """Get member category by Urdu name."""
        return db.query(MemberCategory).filter(MemberCategory.name_ur == name_ur).first()

    @staticmethod
    def get_all_active(db: Session) -> List[MemberCategory]:
        """Get all active member categories."""
        return db.query(MemberCategory).filter(MemberCategory.is_active == True).all()

    @staticmethod
    def create_category(db: Session, **kwargs) -> MemberCategory:
        """Create a new member category."""
        return CRUDBase.create(db, MemberCategory, **kwargs)


# ============================================
# Assignment CRUD
# ============================================

class CRUDAssignment:
    @staticmethod
    def get_by_member(db: Session, member_id: int) -> List[Assignment]:
        """Get all assignments for a member."""
        return db.query(Assignment).filter(Assignment.member_id == member_id).all()

    @staticmethod
    def get_by_geographic_unit(db: Session, unit_id: int) -> List[Assignment]:
        """Get all assignments for a geographic unit."""
        return db.query(Assignment).filter(Assignment.geographic_unit_id == unit_id).all()

    @staticmethod
    def get_primary_assignment(db: Session, member_id: int) -> Optional[Assignment]:
        """Get the primary assignment for a member."""
        return db.query(Assignment).filter(
            Assignment.member_id == member_id,
            Assignment.is_primary == True
        ).first()

    @staticmethod
    def create_assignment(db: Session, **kwargs) -> Assignment:
        """Create a new assignment."""
        return CRUDBase.create(db, Assignment, **kwargs)

    @staticmethod
    def update_assignment(db: Session, db_obj: Assignment, **kwargs) -> Assignment:
        """Update an assignment."""
        return CRUDBase.update(db, db_obj, **kwargs)

    @staticmethod
    def end_assignment(db: Session, db_obj: Assignment) -> Assignment:
        """End an assignment (set end_date)."""
        db_obj.end_date = datetime.utcnow()
        db.commit()
        db.refresh(db_obj)
        return db_obj


# ============================================
# Member CRUD
# ============================================

class CRUDMember:
    @staticmethod
    def get_by_membership_number(db: Session, membership_number: str) -> Optional[Member]:
        """Get member by membership number."""
        return db.query(Member).filter(Member.membership_number == membership_number).first()

    @staticmethod
    def get_by_user(db: Session, user_id: int) -> Optional[Member]:
        """Get member profile by user ID."""
        return db.query(Member).filter(Member.user_id == user_id).first()

    @staticmethod
    def create_member(db: Session, **kwargs) -> Member:
        """Create a new member profile."""
        return CRUDBase.create(db, Member, **kwargs)

    @staticmethod
    def update_status(db: Session, db_obj: Member, new_status: str) -> Member:
        """Update member status with history tracking."""
        from ..models import MembershipStatusHistory
        old_status = db_obj.status
        db_obj.status = new_status
        db.commit()
        db.refresh(db_obj)

        # Record status change history
        # Note: The changed_by user ID would need to be passed; simplified here
        db.add(MembershipStatusHistory(
            member_id=db_obj.id,
            previous_status=old_status,
            new_status=new_status,
            reason="Status update",
            changed_by=0  # Will be set by API layer
        ))
        db.commit()
        return db_obj

    @staticmethod
    def update(db: Session, db_obj: Member, **kwargs) -> Member:
        """Update member."""
        return CRUDBase.update(db, db_obj, **kwargs)


# ============================================
# Announcement CRUD
# ============================================

class CRUDAnnouncement:
    @staticmethod
    def get_by_scope(db: Session, scope_level: str, scope_unit_id: int = None) -> List[Announcement]:
        """Get announcements by scope level."""
        query = db.query(Announcement).filter(Announcement.scope_level == scope_level)
        if scope_unit_id:
            query = query.filter(Announcement.scope_unit_id == scope_unit_id)
        return query.all()

    @staticmethod
    def get_pinned(db: Session) -> List[Announcement]:
        """Get all pinned announcements."""
        return db.query(Announcement).filter(Announcement.pinned == True).all()

    @staticmethod
    def create_announcement(db: Session, **kwargs) -> Announcement:
        """Create a new announcement."""
        return CRUDBase.create(db, Announcement, **kwargs)

    @staticmethod
    def update_announcement(db: Session, db_obj: Announcement, **kwargs) -> Announcement:
        """Update an announcement."""
        return CRUDBase.update(db, db_obj, **kwargs)

    @staticmethod
    def mark_read(db: Session, db_obj: AnnouncementRead, user_id: int) -> AnnouncementRead:
        """Mark an announcement as read for a user."""
        # Check if already read
        existing = db.query(AnnouncementRead).filter(
            AnnouncementRead.announcement_id == db_obj.id,
            AnnouncementRead.user_id == user_id
        ).first()
        if existing:
            return existing
        return CRUDBase.create(db, AnnouncementRead, announcement_id=db_obj.id, user_id=user_id)


# ============================================
# Group CRUD
# ============================================

class CRUDGroup:
    @staticmethod
    def get_by_category(db: Session, category_id: int) -> List[Group]:
        """Get groups by member category."""
        return db.query(Group).filter(Group.category_id == category_id, Group.is_active == True).all()

    @staticmethod
    def get_by_geographic_unit(db: Session, unit_id: int) -> List[Group]:
        """Get groups by geographic unit."""
        return db.query(Group).filter(Group.geographic_unit_id == unit_id, Group.is_active == True).all()

    @staticmethod
    def get_by_department(db: Session, department_id: int) -> List[Group]:
        """Get groups by department."""
        return db.query(Group).filter(Group.department_id == department_id, Group.is_active == True).all()

    @staticmethod
    def create_group(db: Session, **kwargs) -> Group:
        """Create a new group."""
        return CRUDBase.create(db, Group, **kwargs)

    @staticmethod
    def add_member_to_group(db: Session, **kwargs) -> GroupMember:
        """Add a member to a group."""
        return CRUDBase.create(db, GroupMember, **kwargs)

    @staticmethod
    def remove_member_from_group(db: Session, group_id: int, user_id: int) -> bool:
        """Remove a member from a group."""
        group_member = db.query(GroupMember).filter(
            GroupMember.group_id == group_id,
            GroupMember.user_id == user_id
        ).first()
        if group_member:
            db.delete(group_member)
            db.commit()
            return True
        return False


# ============================================
# Message CRUD
# ============================================

class CRUDMessage:
    @staticmethod
    def get_by_group(db: Session, group_id: int) -> List[Message]:
        """Get all messages for a group."""
        return db.query(Message).filter(Message.group_id == group_id, Message.deleted_at.is_(None)).order_by(Message.created_at.desc()).all()

    @staticmethod
    def get_recent(db: Session, group_id: int, limit: int = 50) -> List[Message]:
        """Get recent messages for a group."""
        return db.query(Message).filter(
            Message.group_id == group_id,
            Message.deleted_at.is_(None)
        ).order_by(Message.created_at.desc()).limit(limit).all()

    @staticmethod
    def create_message(db: Session, **kwargs) -> Message:
        """Create a new message."""
        return CRUDBase.create(db, Message, **kwargs)

    @staticmethod
    def get_message(db: Session, message_id: int) -> Optional[Message]:
        """Get a single message by ID."""
        return db.query(Message).filter(Message.id == message_id).first()

    @staticmethod
    def create_reaction(db: Session, **kwargs) -> MessageReaction:
        """Create a message reaction."""
        return CRUDBase.create(db, MessageReaction, **kwargs)

    @staticmethod
    def create_mention(db: Session, **kwargs) -> MessageMention:
        """Create a message mention."""
        return CRUDBase.create(db, MessageMention, **kwargs)

    @staticmethod
    def create_pin(db: Session, **kwargs) -> MessagePin:
        """Pin a message."""
        return CRUDBase.create(db, MessagePin, **kwargs)

    @staticmethod
    def create_file(db: Session, **kwargs) -> MessageFile:
        """Create a message file attachment."""
        return CRUDBase.create(db, MessageFile, **kwargs)

    @staticmethod
    def soft_delete_message(db: Session, db_obj: Message) -> Message:
        """Soft delete a message."""
        db_obj.deleted_at = datetime.utcnow()
        db.commit()
        db.refresh(db_obj)
        return db_obj


# ============================================
# AuditLog CRUD
# ============================================

class CRUDAuditLog:
    @staticmethod
    def log_action(db: Session, actor_id: int, action: str, target_table: str = None,
                   target_id: int = None, details: str = "", ip_address: str = None) -> AuditLog:
        """Log an action to the audit trail."""
        from ..models import AuditLog as AuditLogModel
        log_entry = AuditLogModel(
            actor_id=actor_id,
            action=action,
            target_table=target_table,
            target_id=target_id,
            details=details,
            ip_address=ip_address
        )
        return CRUDBase.create(db, AuditLogModel, **{c.name: getattr(log_entry, c.name) for c in AuditLogModel.__table__.columns})

