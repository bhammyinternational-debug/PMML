"""Member management routes."""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import User, Member, GeographicUnit, Assignment, MemberCategory
from ..auth import get_current_user

router = APIRouter(prefix="/members", tags=["Members"])


@router.post("/register")
def register_member(
    full_name_ur: str,
    mobile: str = None,
    province_id: int = None,
    division_id: int = None,
    district_id: int = None,
    tehsil_id: int = None,
    uc_id: int = None,
    ward_id: int = None,
    sector_id: int = None,
    occupation: str = None,
    skills: str = None,
    activities: str = None,
    responsibilities: str = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Register a new member directly (by authorized official)."""
    # Validate geographic unit IDs exist
    unit_fields = {
        "province_id": province_id,
        "division_id": division_id,
        "district_id": district_id,
        "tehsil_id": tehsil_id,
        "uc_id": uc_id,
        "ward_id": ward_id,
        "sector_id": sector_id,
    }
    for field, value in unit_fields.items():
        if value:
            unit = db.query(GeographicUnit).filter(GeographicUnit.id == value).first()
            if not unit:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Invalid {field}: unit not found",
                )

    # Generate membership number
    membership_number = f"PMML-{current_user.id:06d}"

    # Create member record
    new_member = Member(
        user_id=current_user.id,
        membership_number=membership_number,
        full_name_ur=full_name_ur,
        mobile=mobile,
        province_id=province_id,
        division_id=division_id,
        district_id=district_id,
        tehsil_id=tehsil_id,
        uc_id=uc_id,
        ward_id=ward_id,
        sector_id=sector_id,
        occupation=occupation,
        skills=skills,
        activities=activities,
        responsibilities=responsibilities,
        status="Pending Approval",
    )
    db.add(new_member)
    db.commit()
    db.refresh(new_member)

    return {
        "message": "Member registered successfully",
        "member_id": new_member.id,
        "membership_number": membership_number,
        "status": "Pending Approval",
    }


@router.get("/all")
def get_all_members(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    skip: int = 0,
    limit: int = 100,
):
    """List members (filtered by user scope)."""
    scope = current_user.get_accessible_scope()
    if scope is None:
        # Central admin sees all
        return db.query(Member).offset(skip).limit(limit).all()

    rank_order = {
        "central": 0, "provincial": 1, "divisional": 2,
        "district": 3, "tehsil": 4, "uc": 5, "ward": 6, "other": 7,
    }
    my_rank = rank_order.get(current_user.role, 7)
    all_members = db.query(Member).offset(skip).limit(limit).all()
    return [
        m for m in all_members
        if rank_order.get(m.user.role if m.user else "other", 7) >= my_rank
    ]

    # Filter by each geographic field that the user has access to
    filters = []
    for field_name in ["province_id", "division_id", "district_id", "tehsil_id", "uc_id", "ward_id", "sector_id"]:
        value = scope.get(field_name)
        if value:
            filters.append(getattr(Member, field_name) == value)

    if filters:
        from sqlalchemy import or_
        query = query.filter(or_(*filters))

    return query.offset(skip).limit(limit).all()


@router.get("/{member_id}")
def get_member(
    member_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Get a specific member (scoped access)."""
    member = db.query(Member).filter(Member.id == member_id).first()
    if not member:
        raise HTTPException(status_code=404, detail="Member not found")

    scope = current_user.get_accessible_scope()
    if scope is None:
        return member  # Central admin can access all

    # Check overlap between member scope and user scope
    overlap = False
    for field in ["province_id", "division_id", "district_id", "tehsil_id", "uc_id", "ward_id", "sector_id"]:
        user_val = scope.get(field)
        member_val = getattr(member, field, None)
        if user_val and member_val and user_val == member_val:
            overlap = True
            break

    if not overlap:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied to this member",
        )

    return member


@router.put("/{member_id}")
def update_member(
    member_id: int,
    full_name_ur: str = None,
    mobile: str = None,
    status: str = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Update member profile."""
    member = db.query(Member).filter(Member.id == member_id).first()
    if not member:
        raise HTTPException(status_code=404, detail="Member not found")

    # Check permissions
    scope = current_user.get_accessible_scope()
    if scope is not None:
        # Check if member is within user's scope
        overlap = False
        for field in ["province_id", "division_id", "district_id", "tehsil_id", "uc_id", "ward_id", "sector_id"]:
            user_val = scope.get(field)
            member_val = getattr(member, field, None)
            if user_val and member_val and user_val == member_val:
                overlap = True
                break
        if not overlap:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied to update this member",
            )

    # Update fields
    if full_name_ur is not None:
        member.full_name_ur = full_name_ur
    if mobile is not None:
        member.mobile = mobile
    if status is not None:
        member.status = status

    db.commit()
    db.refresh(member)
    return member


@router.get("/{member_id}/assignments")
def get_member_assignments(
    member_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Get all assignments of a member."""
    member = db.query(Member).filter(Member.id == member_id).first()
    if not member:
        raise HTTPException(status_code=404, detail="Member not found")

    scope = current_user.get_accessible_scope()
    if scope is not None:
        # Check if member is within user's scope
        overlap = False
        for field in ["province_id", "division_id", "district_id", "tehsil_id", "uc_id", "ward_id", "sector_id"]:
            user_val = scope.get(field)
            member_val = getattr(member, field, None)
            if user_val and member_val and user_val == member_val:
                overlap = True
                break
        if not overlap:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied to this member's assignments",
            )

    assignments = db.query(Assignment).filter(Assignment.member_id == member.user_id).all()
    return assignments


@router.get("/{member_id}/status-history")
def get_member_status_history(
    member_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Get status history of a member."""
    member = db.query(Member).filter(Member.id == member_id).first()
    if not member:
        raise HTTPException(status_code=404, detail="Member not found")

    scope = current_user.get_accessible_scope()
    if scope is not None:
        # Check if member is within user's scope
        overlap = False
        for field in ["province_id", "division_id", "district_id", "tehsil_id", "uc_id", "ward_id", "sector_id"]:
            user_val = scope.get(field)
            member_val = getattr(member, field, None)
            if user_val and member_val and user_val == member_val:
                overlap = True
                break
        if not overlap:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied to this member's history",
            )

    from ..models import MembershipStatusHistory
    history = db.query(MembershipStatusHistory).filter(MembershipStatusHistory.member_id == member_id).all()
    return history