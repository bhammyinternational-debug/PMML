"""Search and analytics routes."""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import User, Member, Department, GeographicUnit, Assignment
from ..auth import get_current_user

router = APIRouter(prefix="/search", tags=["Search"])


@router.get("/members")
def search_members(
    query: str = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Search members based on query."""
    scope = current_user.get_accessible_scope()

    query_filter = Member

    if scope is not None:
        # Filter by geographic scope
        filters = []
        for field in ["province_id", "division_id", "district_id", "tehsil_id", "uc_id", "ward_id", "sector_id"]:
            value = scope.get(field)
            if value:
                filters.append(getattr(Member, field) == value)

        if filters:
            from sqlalchemy import or_
            query_filter = query_filter.filter(or_(*filters))

    # Apply text search
    if query:
        query = query.lower()
        query_filter = query_filter.filter(
            (Member.full_name_ur.ilike(f"%{query}%")) |
            (Member.membership_number.ilike(f"%{query}%")) |
n        )

    return query_filter.all()


@router.get("/departments")
def search_departments(
    query: str = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Search departments."""
    if current_user.role != "central":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only Central Admin can search all departments",
        )

    query_filter = Department.filter(Department.is_active == True)

    if query:
        query = query.lower()
        query_filter = query_filter.filter(
            (Department.name_ur.ilike(f"%{query}%")) |
            (Department.name_en.ilike(f"%{query}%"))
        )

    return query_filter.all()


@router.get("/users")
def search_users(
    query: str = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Search users."""
    if current_user.role != "central":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only Central Admin can search all users",
        )

    query_filter = User.filter(User.is_active == True)

    if query:
        query = query.lower()
        query_filter = query_filter.filter(
            (User.username.ilike(f"%{query}%"))
        )

    return query_filter.all()


@router.get("/analytics/overview")
def get_analytics_overview(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Get analytics overview based on user role."""
    scope = current_user.get_accessible_scope()

    if current_user.role == "central":
        # Central admin sees full analytics
        return {
            "total_users": db.query(User).count(),
            "total_members": db.query(Member).count(),
            "total_departments": db.query(Department).count(),
            "total_geographic_units": db.query(GeographicUnit).count(),
            "pending_approvals": db.query(Member).filter(Member.status == "Pending Approval").count(),
            "active_users": db.query(User).filter(User.is_active == True).count(),
            "inactive_users": db.query(User).filter(User.is_active == False).count(),
            "frozen_members": db.query(Member).filter(Member.status == "Frozen").count(),
            "assignments": db.query(Assignment).count(),
        }

    elif current_user.role == "provincial":
        # Provincial admin sees provincial analytics
        return {
            "members": db.query(Member).filter(Member.province_id == current_user.province_id).count(),
            "departments": db.query(Department).filter(Department.is_active == True).count(),
            "assignments": db.query(Assignment).filter(Assignment.geographic_unit_id == current_user.province_id).count(),
            "pending_approvals": db.query(Member).filter(
                Member.status == "Pending Approval",
                Member.province_id == current_user.province_id
            ).count(),
        }

    else:
        # Other roles see limited analytics
        return {
            "assignments": db.query(Assignment).filter(Assignment.member_id == current_user.id).count(),
            "member_status": current_user.member_profile.status if hasattr(current_user, 'member_profile') else None,
        }