"""Central Admin panel routes."""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import User, GeographicUnit, Department, Member, Assignment
from ..auth import get_current_user
from ..crud.base import CRUDMember, CRUDAssignment

router = APIRouter(prefix="/admin", tags=["Admin"])


def get_admin_user(current_user: User = Depends(get_current_user)):
    """Dependency to check if user is a Central Admin."""
    if current_user.role != "central":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only Central Admin can access this route",
        )
    return current_user


@router.get("/dashboard")
def admin_dashboard(
    current_user: User = Depends(get_admin_user),
    db: Session = Depends(get_db),
):
    """Central Admin dashboard overview."""
    from sqlalchemy import func

    # Count users by role
    users_by_role = db.query(User.role, func.count(User.id)).group_by(User.role).all()

    # Count geographic units
    units = db.query(GeographicUnit).count()

    # Count departments
    departments = db.query(Department).count()

    # Count members
    members = db.query(Member).count()

    # Count pending approvals
    pending = db.query(Member).filter(Member.status == "Pending Approval").count()

    return {
        "user": {
            "id": current_user.id,
            "username": current_user.username,
            "role": current_user.role,
        },
        "stats": {
            "users_by_role": dict(users_by_role),
            "geographic_units": units,
            "departments": departments,
            "members": members,
            "pending_approvals": pending,
        },
    }


@router.get("/users")
def get_users(
    current_user: User = Depends(get_admin_user),
    db: Session = Depends(get_db),
    skip: int = 0,
    limit: int = 100,
):
    """Get list of users."""
    users = db.query(User).offset(skip).limit(limit).all()
    return users


@router.get("/users/{user_id}")
def get_user(
    user_id: int,
    current_user: User = Depends(get_admin_user),
    db: Session = Depends(get_db),
):
    """Get user details by ID."""
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    return user


@router.put("/users/{user_id}")
def update_user(
    user_id: int,
    current_user: User = Depends(get_admin_user),
    db: Session = Depends(get_db),
    status: str = None,
    role: str = None,
):
    """Update user status or role."""
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

    if status is not None:
        user.is_active = (status == "Active")
    if role is not None:
        user.role = role

    db.commit()
    return user


@router.post("/departments")
def create_department(
    name_ur: str,
    name_en: str = None,
    description: str = None,
    current_user: User = Depends(get_admin_user),
    db: Session = Depends(get_db),
):
    """Create a new department."""
    if not name_ur:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Department name (Urdu) is required",
        )

    new_department = Department(
        name_ur=name_ur,
        name_en=name_en,
        description=description,
        is_active=True,
    )
    db.add(new_department)
    db.commit()
    db.refresh(new_department)
    return new_department


@router.get("/departments")
def get_departments(
    current_user: User = Depends(get_admin_user),
    db: Session = Depends(get_db),
):
    """Get all departments."""
    departments = db.query(Department).filter(Department.is_active == True).all()
    return departments


@router.put("/departments/{department_id}")
def update_department(
    department_id: int,
    name_ur: str = None,
    name_en: str = None,
    description: str = None,
    is_active: bool = None,
    current_user: User = Depends(get_admin_user),
    db: Session = Depends(get_db),
):
    """Update department."""
    department = db.query(Department).filter(Department.id == department_id).first()
    if not department:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Department not found")

    if name_ur is not None:
        department.name_ur = name_ur
    if name_en is not None:
        department.name_en = name_en
    if description is not None:
        department.description = description
    if is_active is not None:
        department.is_active = is_active

    db.commit()
    db.refresh(department)
    return department


@router.post("/members/{member_id}/approve")
def approve_member(
    member_id: int,
    current_user: User = Depends(get_admin_user),
    db: Session = Depends(get_db),
):
    """Approve a pending member."""
    member = db.query(Member).filter(Member.id == member_id).first()
    if not member:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Member not found")

    if member.status != "Pending Approval":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Member is not pending approval",
        )

    member.status = "Active"
    db.commit()
    db.refresh(member)

    # Activate the user account
    user = db.query(User).filter(User.id == member.user_id).first()
    if user:
        user.is_active = True
        db.commit()

    return {"message": "Member approved successfully", "member": member}


@router.post("/members/{member_id}/reject")
def reject_member(
    member_id: int,
    reason: str = "Rejected",
    current_user: User = Depends(get_admin_user),
    db: Session = Depends(get_db),
):
    """Reject a member registration."""
    member = db.query(Member).filter(Member.id == member_id).first()
    if not member:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Member not found")

    if member.status != "Pending Approval":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Member is not pending approval",
        )

    member.status = "Rejected"
    db.commit()
    db.refresh(member)

    # Deactivate the user account
    user = db.query(User).filter(User.id == member.user_id).first()
    if user:
        user.is_active = False
        db.commit()

    return {"message": "Member rejected", "member": member}


@router.post("/members/{member_id}/freeze")
def freeze_member(
    member_id: int,
    reason: str = "",
    current_user: User = Depends(get_admin_user),
    db: Session = Depends(get_db),
):
    """Freeze a member account."""
    member = db.query(Member).filter(Member.id == member_id).first()
    if not member:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Member not found")

    previous_status = member.status
    member.status = "Frozen"

    # Create status history
    from ..models import MembershipStatusHistory
    history = MembershipStatusHistory(
        member_id=member_id,
        previous_status=previous_status,
        new_status="Frozen",
        reason=reason,
        changed_by=current_user.id,
    )
    db.add(history)

    db.commit()
    db.refresh(member)

    return {"message": "Member frozen", "member": member, "history": history}


@router.get("/audit-logs")
def get_audit_logs(
    limit: int = 50,
    current_user: User = Depends(get_admin_user),
    db: Session = Depends(get_db),
):
    """View recent system audit logs (Central Admin only)."""
    from ..models import AuditLog
    logs = db.query(AuditLog).order_by(AuditLog.created_at.desc()).limit(limit).all()
    return [
        {
            "id": log.id,
            "user_id": log.user_id,
            "action": log.action,
            "target_type": log.target_type,
            "target_id": log.target_id,
            "details": log.details,
            "created_at": log.created_at.isoformat() if log.created_at else None,
        }
        for log in logs
    ]



@router.post("/backup")
def trigger_backup(
    current_user: User = Depends(get_admin_user),
):
    """Trigger a database backup (Central Admin only)."""
    from backup_db import backup_database
    path = backup_database()
    return {"message": "ڈیٹا بیس بیک اپ مکمل ہو گیا", "backup_path": path}



@router.post("/members/{member_id}/set-role")
def set_member_role(
    member_id: int,
    role: str,
    unit_id: int = None,
    current_user: User = Depends(get_admin_user),
    db: Session = Depends(get_db),
):
    """Make a member admin of a specific role and optional geographic unit."""
    member = db.query(Member).filter(Member.id == member_id).first()
    if not member or not member.user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Member not found")
    member.user.role = role
    if unit_id:
        from ..models import MemberCategory
        existing = db.query(Assignment).filter(Assignment.member_id == member.id).first()
        if existing:
            existing.geographic_unit_id = unit_id
            existing.position_ur = role
        else:
            cat = db.query(MemberCategory).first()
            if cat:
                db.add(Assignment(
                    member_id=member.id,
                    category_id=cat.id,
                    geographic_unit_id=unit_id,
                    position_ur=role,
                    is_primary=True,
                ))
    db.commit()
    return {"message": "ایڈمن مقرر کر دیا گیا", "role": role, "unit_id": unit_id}
