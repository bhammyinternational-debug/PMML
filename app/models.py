"""Database models for PMML Organizational Management App."""
from datetime import datetime

from sqlalchemy import Column, Integer, String, DateTime, Boolean, ForeignKey, JSON, Text
from sqlalchemy.orm import relationship

from .database import Base


# ============================================
# User
# ============================================
class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, index=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    role = Column(String(50), nullable=False)  # central, provincial, divisional, district, tehsil, uc, ward, department_head, department_assistant, other
    province_id = Column(Integer, ForeignKey("geographic_units.id"), nullable=True)
    division_id = Column(Integer, ForeignKey("geographic_units.id"), nullable=True)
    district_id = Column(Integer, ForeignKey("geographic_units.id"), nullable=True)
    tehsil_id = Column(Integer, ForeignKey("geographic_units.id"), nullable=True)
    uc_id = Column(Integer, ForeignKey("geographic_units.id"), nullable=True)
    ward_id = Column(Integer, ForeignKey("geographic_units.id"), nullable=True)
    department_id = Column(Integer, ForeignKey("departments.id"), nullable=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    member_profile = relationship("Member", back_populates="user", uselist=False, cascade="all, delete-orphan")
    assignments = relationship("Assignment", back_populates="member", cascade="all, delete-orphan")
    audit_logs = relationship("AuditLog", back_populates="actor")
    user_audit_logs = relationship("UserAuditLog", back_populates="user")
    files = relationship("File", back_populates="uploader")
    messages = relationship("Message", back_populates="sender")
    group_memberships = relationship("GroupMember", back_populates="user")
    announcement_reads = relationship("AnnouncementRead", back_populates="user")
    announcements_created = relationship("Announcement", back_populates="creator")
    statuses_changed = relationship("MembershipStatusHistory", back_populates="changed_by_user")
    groups_created = relationship("Group", back_populates="creator")
    message_pins = relationship("MessagePin", back_populates="pinned_by_user")
    message_reactions = relationship("MessageReaction", back_populates="user")
    message_mentions = relationship("MessageMention", back_populates="user")

    def get_accessible_scope(self):
        """Return the geographic scope IDs this user can access.

        Central admin -> None (unrestricted). Others -> the specific ids.
        """
        if self.role == "central":
            return None  # None means unrestricted
        return {
            "province_id": self.province_id,
            "division_id": self.division_id,
            "district_id": self.district_id,
            "tehsil_id": self.tehsil_id,
            "uc_id": self.uc_id,
            "ward_id": self.ward_id,
            "department_id": self.department_id,
        }


# ============================================
# Role
# ============================================
class Role(Base):
    __tablename__ = "roles"

    id = Column(Integer, primary_key=True)
    name = Column(String(50), unique=True, nullable=False)
    scope_level = Column(String(50), nullable=False)
    permissions = Column(JSON, default=dict)  # {"view_hierarchy": true, ...}


# ============================================
# GeographicUnit
# ============================================
class GeographicUnit(Base):
    __tablename__ = "geographic_units"

    id = Column(Integer, primary_key=True, index=True)
    name_ur = Column(String(100), nullable=False)
    name_en = Column(String(100), nullable=True)
    level = Column(String(50), nullable=False)  # central, province, division, district, tehsil, uc, ward, sector
    parent_id = Column(Integer, ForeignKey("geographic_units.id"), nullable=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    parent = relationship("GeographicUnit", remote_side=[id], back_populates="children")
    children = relationship("GeographicUnit", back_populates="parent")
    assignments = relationship("Assignment", back_populates="geographic_unit")
    groups = relationship("Group", back_populates="geographic_unit")


# ============================================
# Department
# ============================================
class Department(Base):
    __tablename__ = "departments"

    id = Column(Integer, primary_key=True, index=True)
    name_ur = Column(String(100), nullable=False)
    name_en = Column(String(100), nullable=True)
    description = Column(Text, nullable=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    members = relationship("Assignment", back_populates="department")
    announcements = relationship("Announcement", back_populates="department")
    groups = relationship("Group", back_populates="department")


# ============================================
# MemberCategory
# ============================================
class MemberCategory(Base):
    __tablename__ = "member_categories"

    id = Column(Integer, primary_key=True, index=True)
    name_ur = Column(String(100), nullable=False)  # e.g., عہدیداران, کارکنان
    name_en = Column(String(100), nullable=True)
    description = Column(Text, nullable=True)
    is_configurable = Column(Boolean, default=True)
    is_active = Column(Boolean, default=True)

    assignments = relationship("Assignment", back_populates="category")
    groups = relationship("Group", back_populates="category")


# ============================================
# Assignment
# ============================================
class Assignment(Base):
    """Link between members and departments/geographic units."""
    __tablename__ = "assignments"

    id = Column(Integer, primary_key=True, index=True)
    member_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    department_id = Column(Integer, ForeignKey("departments.id"), nullable=True)
    category_id = Column(Integer, ForeignKey("member_categories.id"), nullable=False)
    position_ur = Column(String(200), nullable=False)  # Urdu position title
    geographic_unit_id = Column(Integer, ForeignKey("geographic_units.id"), nullable=False)
    start_date = Column(DateTime, default=datetime.utcnow)
    end_date = Column(DateTime, nullable=True)
    is_primary = Column(Boolean, default=True)
    history = Column(JSON, default=dict)  # History of assignments

    member = relationship("User", back_populates="assignments")
    department = relationship("Department", back_populates="members")
    category = relationship("MemberCategory", back_populates="assignments")
    geographic_unit = relationship("GeographicUnit", back_populates="assignments")


# ============================================
# Member
# ============================================
class Member(Base):
    __tablename__ = "members"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), unique=True, nullable=False)
    membership_number = Column(String(50), unique=True, nullable=False)
    full_name_ur = Column(String(100), nullable=False)  # Full name in Urdu
    mobile = Column(String(20), nullable=True)
    profile_photo = Column(String(255), nullable=True)  # Path to image file
    registration_date = Column(DateTime, default=datetime.utcnow)
    status = Column(String(20), default="Active")  # Active, Frozen, Inactive, Pending Approval
    province_id = Column(Integer, ForeignKey("geographic_units.id"), nullable=True)
    division_id = Column(Integer, ForeignKey("geographic_units.id"), nullable=True)
    district_id = Column(Integer, ForeignKey("geographic_units.id"), nullable=True)
    tehsil_id = Column(Integer, ForeignKey("geographic_units.id"), nullable=True)
    uc_id = Column(Integer, ForeignKey("geographic_units.id"), nullable=True)
    ward_id = Column(Integer, ForeignKey("geographic_units.id"), nullable=True)
    sector_id = Column(Integer, ForeignKey("geographic_units.id"), nullable=True)
    occupation = Column(String(100), nullable=True)
    skills = Column(JSON, default=dict)  # {"writing": 5, "public speaking": 3}
    activities = Column(Text, nullable=True)
    responsibilities = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    user = relationship("User", back_populates="member_profile")
    status_history = relationship("MembershipStatusHistory", back_populates="member")


# ============================================
# MembershipStatusHistory
# ============================================
class MembershipStatusHistory(Base):
    """Track status changes for members."""
    __tablename__ = "membership_status_history"

    id = Column(Integer, primary_key=True, index=True)
    member_id = Column(Integer, ForeignKey("members.id"), nullable=False)
    previous_status = Column(String(20), nullable=False)
    new_status = Column(String(20), nullable=False)
    reason = Column(Text, nullable=False)
    changed_by = Column(Integer, ForeignKey("users.id"), nullable=False)
    changed_at = Column(DateTime, default=datetime.utcnow)
    approval_chain = Column(JSON, default=dict)  # Optional: who approved, when

    member = relationship("Member", back_populates="status_history")
    changed_by_user = relationship("User", back_populates="statuses_changed")


# ============================================
# Announcement
# ============================================
class Announcement(Base):
    """Organization announcements."""
    __tablename__ = "announcements"

    id = Column(Integer, primary_key=True, index=True)
    title_ur = Column(String(200), nullable=False)
    content_ur = Column(Text, nullable=False)
    media_url = Column(String(255), nullable=True)  # URL to image, video, audio, document
    media_type = Column(String(50), nullable=True)  # image, video, audio, document, text
    scope_level = Column(String(50), nullable=False)  # central, province, division, district, tehsil, department
    scope_unit_id = Column(Integer, nullable=True)  # For province/district/etc.
    department_id = Column(Integer, ForeignKey("departments.id"), nullable=True)
    pinned = Column(Boolean, default=False)
    created_by = Column(Integer, ForeignKey("users.id"), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    event_date = Column(DateTime, nullable=True)
    location_ur = Column(String(200), nullable=True)

    creator = relationship("User", back_populates="announcements_created")
    department = relationship("Department", back_populates="announcements")
    reads = relationship("AnnouncementRead", back_populates="announcement")


# ============================================
# AnnouncementRead
# ============================================
class AnnouncementRead(Base):
    """Track read status of announcements."""
    __tablename__ = "announcement_reads"

    id = Column(Integer, primary_key=True, index=True)
    announcement_id = Column(Integer, ForeignKey("announcements.id"), nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    read_at = Column(DateTime, default=datetime.utcnow)

    announcement = relationship("Announcement", back_populates="reads")
    user = relationship("User", back_populates="announcement_reads")


# ============================================
# Group
# ============================================
class Group(Base):
    """Group messaging."""
    __tablename__ = "groups"

    id = Column(Integer, primary_key=True, index=True)
    name_ur = Column(String(100), nullable=False)
    description = Column(Text, nullable=True)
    photo_url = Column(String(255), nullable=True)
    category_id = Column(Integer, ForeignKey("member_categories.id"), nullable=True)
    department_id = Column(Integer, ForeignKey("departments.id"), nullable=True)
    geographic_unit_id = Column(Integer, ForeignKey("geographic_units.id"), nullable=True)
    created_by = Column(Integer, ForeignKey("users.id"), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    is_active = Column(Boolean, default=True)

    category = relationship("MemberCategory", back_populates="groups")
    department = relationship("Department", back_populates="groups")
    geographic_unit = relationship("GeographicUnit", back_populates="groups")
    creator = relationship("User", back_populates="groups_created")
    members = relationship("GroupMember", back_populates="group")
    messages = relationship("Message", back_populates="group")


# ============================================
# GroupMember
# ============================================
class GroupMember(Base):
    """Members of groups."""
    __tablename__ = "group_members"

    id = Column(Integer, primary_key=True, index=True)
    group_id = Column(Integer, ForeignKey("groups.id"), nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    role = Column(String(20), default="member")  # admin, member
    joined_at = Column(DateTime, default=datetime.utcnow)

    group = relationship("Group", back_populates="members")
    user = relationship("User", back_populates="group_memberships")


# ============================================
# Message
# ============================================
class Message(Base):
    """Messages within groups."""
    __tablename__ = "messages"

    id = Column(Integer, primary_key=True, index=True)
    group_id = Column(Integer, ForeignKey("groups.id"), nullable=False)
    sender_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    content = Column(Text, nullable=False)
    media_url = Column(String(255), nullable=True)
    media_type = Column(String(50), nullable=True)  # image, video, document, voice
    reply_to_id = Column(Integer, ForeignKey("messages.id"), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    edited_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    deleted_at = Column(DateTime, nullable=True)

    group = relationship("Group", back_populates="messages")
    sender = relationship("User", back_populates="messages")
    reply_to = relationship("Message", remote_side=[id])
    reactions = relationship("MessageReaction", back_populates="message")
    mentions = relationship("MessageMention", back_populates="message")
    pins = relationship("MessagePin", back_populates="message")
    files = relationship("MessageFile", back_populates="message")


# ============================================
# MessageReaction
# ============================================
class MessageReaction(Base):
    """Reactions to messages."""
    __tablename__ = "message_reactions"

    id = Column(Integer, primary_key=True, index=True)
    message_id = Column(Integer, ForeignKey("messages.id"), nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    emoji = Column(String(20), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    message = relationship("Message", back_populates="reactions")
    user = relationship("User", back_populates="message_reactions")


# ============================================
# MessageMention
# ============================================
class MessageMention(Base):
    """Mentions in messages."""
    __tablename__ = "message_mentions"

    id = Column(Integer, primary_key=True, index=True)
    message_id = Column(Integer, ForeignKey("messages.id"), nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)

    message = relationship("Message", back_populates="mentions")
    user = relationship("User", back_populates="message_mentions")


# ============================================
# MessagePin
# ============================================
class MessagePin(Base):
    """Pinned messages."""
    __tablename__ = "message_pins"

    id = Column(Integer, primary_key=True, index=True)
    message_id = Column(Integer, ForeignKey("messages.id"), nullable=False)
    pinned_by = Column(Integer, ForeignKey("users.id"), nullable=False)
    pinned_at = Column(DateTime, default=datetime.utcnow)

    message = relationship("Message", back_populates="pins")
    pinned_by_user = relationship("User", back_populates="message_pins")


# ============================================
# MessageFile
# ============================================
class MessageFile(Base):
    """Files shared in messages."""
    __tablename__ = "message_files"

    id = Column(Integer, primary_key=True, index=True)
    message_id = Column(Integer, ForeignKey("messages.id"), nullable=False)
    file_url = Column(String(255), nullable=False)  # Stored path or URL
    mime_type = Column(String(100), nullable=False)
    file_size = Column(Integer, nullable=False)
    uploaded_by = Column(Integer, ForeignKey("users.id"), nullable=False)
    uploaded_at = Column(DateTime, default=datetime.utcnow)

    message = relationship("Message", back_populates="files")
    uploader = relationship("User")


# ============================================
# File
# ============================================
class File(Base):
    """Files stored in the system."""
    __tablename__ = "files"

    id = Column(Integer, primary_key=True, index=True)
    original_name = Column(String(255), nullable=False)
    stored_path = Column(String(255), nullable=False)  # Relative path under uploads/
    mime_type = Column(String(100), nullable=False)
    size = Column(Integer, nullable=False)
    uploaded_by = Column(Integer, ForeignKey("users.id"), nullable=False)
    uploaded_at = Column(DateTime, default=datetime.utcnow)

    uploader = relationship("User", back_populates="files")


# ============================================
# AuditLog
# ============================================
class AuditLog(Base):
    """Audit trail for system actions."""
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, index=True)
    actor_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    action = Column(String(100), nullable=False)  # login, create_member, freeze_member, etc.
    target_table = Column(String(50), nullable=True)
    target_id = Column(Integer, nullable=True)
    details = Column(Text, nullable=False)
    ip_address = Column(String(45), nullable=True)  # IPv4/IPv6
    created_at = Column(DateTime, default=datetime.utcnow)

    actor = relationship("User", back_populates="audit_logs")


# ============================================
# UserAuditLog
# ============================================
class UserAuditLog(Base):
    """User-specific audit logs."""
    __tablename__ = "user_audit_logs"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    action = Column(String(100), nullable=False)
    details = Column(Text, nullable=False)
    ip_address = Column(String(45), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="user_audit_logs")



class VoterRecord(Base):
    __tablename__ = "voter_records"

    id = Column(Integer, primary_key=True, index=True)
    cnic = Column(String(20), unique=True, index=True, nullable=False)
    block_code = Column(String(30), index=True, nullable=False)
    full_name_ur = Column(String(150), nullable=False)
    father_name_ur = Column(String(150), nullable=True)
    address_ur = Column(Text, nullable=True)
    polling_station_ur = Column(String(200), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
