"""Assignment management routes."""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import User, Member, Assignment, GeographicUnit, Department
from ..auth import get_current_user

router = APIRouter(prefix="/assignments", tags=["Assignments"])


@router.post("/create")
def create_assignment(
    member_id: int,
    department_id: int = None,
    geographic_unit_id: int = None,
    position_ur: str = "",
    is_primary: bool = True,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Create a new assignment."""
    # Verify member exists
    member = db.query(Member).filter(Member.id == member_id).first()
    if not member:
        raise HTTPException(status_code=404, detail="Member not found")

    # Verify department exists (if provided)
    if department_id:
        department = db.query(Department).filter(Department.id == department_id).first()
        if not department:
            raise HTTPException(status_code=404, detail="Department not found")

    # Verify geographic unit exists (if provided)
    if geographic_unit_id:
        unit = db.query(GeographicUnit).filter(GeographicUnit.id == geographic_unit_id).first()
        if not unit:
            raise HTTPException(status_code=404, detail="Geographic unit not found")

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
                detail="Access denied to this member",
            )

    # Check if geographic unit is within user's scope (if provided)
    if geographic_unit_id:
        unit_in_scope = False
        for field, value in scope.items():
            if value and value == geographic_unit_id:
                unit_in_scope = True
                break
        if not unit_in_scope:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied to this geographic unit",
            )

    # Create assignment
    assignment = Assignment(
        member_id=member_id,
        department_id=department_id,
        geographic_unit_id=geographic_unit_id,
        position_ur=position_ur,
        is_primary=is_primary,
        start_date=None,
        end_date=None,
        history={},
    )
    db.add(assignment)
    db.commit()
    db.refresh(assignment)
    return assignment


@router.get("/{assignment_id}")
def get_assignment(
    assignment_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Get a specific assignment."""
    assignment = db.query(Assignment).filter(Assignment.id == assignment_id).first()
    if not assignment:
        raise HTTPException(status_code=404, detail="Assignment not found")

    # Check permissions
    member = db.query(Member).filter(Member.id == assignment.member_id).first()
    if member:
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
                    detail="Access denied to this assignment",
                )

    return assignment


@router.get("/by-member/{member_id}")
def get_assignments_by_member(
    member_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Get all assignments for a member."""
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
                detail="Access denied to this member's assignments",
            )

    assignments = db.query(Assignment).filter(Assignment.member_id == member_id).all()
    return assignments


@router.get("/by-geographic-unit/{unit_id}")
def get_assignments_by_geographic_unit(
    unit_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Get all assignments for a geographic unit."""
    # Check permissions
    scope = current_user.get_accessible_scope()
    if scope is not None:
        # Check if unit is within user's scope
        unit_in_scope = False
        for field, value in scope.items():
            if value and value == unit_id:
                unit_in_scope = True
                break
        if not unit_in_scope:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied to this geographic unit",
            )

    assignments = db.query(Assignment).filter(Assignment.geographic_unit_id == unit_id).all()
    return assignments


@router.put("/{assignment_id}")
def update_assignment(
    assignment_id: int,
    position_ur: str = None,
    is_primary: bool = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Update an assignment."""
    assignment = db.query(Assignment).filter(Assignment.id == assignment_id).first()
    if not assignment:
        raise HTTPException(status_code=404, detail="Assignment not found")

    member = db.query(Member).filter(Member.id == assignment.member_id).first()
    if member:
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
                    detail="Access denied to this assignment",
                )

    if position_ur is not None:
        assignment.position_ur = position_ur
    if is_primary is not None:
        assignment.is_primary = is_primary

    db.commit()
    db.refresh(assignment)
    return assignment


@router.delete("/{assignment_id}")
def delete_assignment(
    assignment_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Delete an assignment."""
    assignment = db.query(Assignment).filter(Assignment.id == assignment_id).first()
    if not assignment:
        raise HTTPException(status_code=404, detail="Assignment not found")

    member = db.query(Member).filter(Member.id == assignment.member_id).first()
    if member:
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
                    detail="Access denied to this assignment",
                )

    db.delete(assignment)
    db.commit()
    return {"message": "Assignment deleted"}