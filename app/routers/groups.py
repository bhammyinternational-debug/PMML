"""Group management routes."""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import User, Group, GroupMember, MemberCategory, Department, GeographicUnit
from ..auth import get_current_user

router = APIRouter(prefix="/groups", tags=["Groups"])


@router.get("/all")
def get_all_groups(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Get all groups accessible by user."""
    scope = current_user.get_accessible_scope()
    query = db.query(Group).filter(Group.is_active == True)

    if scope is not None:
        # Filter by user's scope
        from sqlalchemy import or_
        conditions = []
        if scope.get("province_id"):
            conditions.append(Group.geographic_unit_id == scope["province_id"])
        if scope.get("division_id"):
            conditions.append(Group.geographic_unit_id == scope["division_id"])
        if scope.get("district_id"):
            conditions.append(Group.geographic_unit_id == scope["district_id"])
        if scope.get("tehsil_id"):
            conditions.append(Group.geographic_unit_id == scope["tehsil_id"])
        if scope.get("department_id"):
            conditions.append(Group.department_id == scope["department_id"])
        if conditions:
            query = query.filter(or_(*conditions))

    return query.all()


@router.get("/{group_id}")
def get_group(
    group_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Get group details."""
    group = db.query(Group).filter(Group.id == group_id).first()
    if not group:
        raise HTTPException(status_code=404, detail="Group not found")

    # Check scope access
    scope = current_user.get_accessible_scope()
    if scope is not None:
        # Check if group is within user's scope
        group_in_scope = False
        if group.geographic_unit_id:
            for field, value in scope.items():
                if value and value == group.geographic_unit_id:
                    group_in_scope = True
                    break
        if not group_in_scope:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied to this group",
            )

    return group


@router.post("/create")
def create_group(
    name_ur: str,
    description: str = None,
    photo_url: str = None,
    category_id: int = None,
    department_id: int = None,
    geographic_unit_id: int = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Create a new group."""
    # Verify category (if provided)
    if category_id:
        category = db.query(MemberCategory).filter(MemberCategory.id == category_id).first()
        if not category:
            raise HTTPException(status_code=404, detail="Member category not found")

    # Verify department (if provided)
    if department_id:
        department = db.query(Department).filter(Department.id == department_id).first()
        if not department:
            raise HTTPException(status_code=404, detail="Department not found")

    # Verify geographic unit (if provided)
    if geographic_unit_id:
        unit = db.query(GeographicUnit).filter(GeographicUnit.id == geographic_unit_id).first()
        if not unit:
            raise HTTPException(status_code=404, detail="Geographic unit not found")

    # Check scope access
    scope = current_user.get_accessible_scope()
    if scope is not None:
        # Check if geographic unit is within user's scope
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
        elif department_id:
            # For department groups, check if department is within scope
            dept_in_scope = False
            if scope.get("department_id") == department_id:
                dept_in_scope = True
            if not dept_in_scope:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Access denied to this department",
                )

    # Create group
    new_group = Group(
        name_ur=name_ur,
        description=description,
        photo_url=photo_url,
        category_id=category_id,
        department_id=department_id,
        geographic_unit_id=geographic_unit_id,
        created_by=current_user.id,
        is_active=True,
    )
    db.add(new_group)
    db.commit()
    db.refresh(new_group)

    # Add creator as group admin
    group_member = GroupMember(
        group_id=new_group.id,
        user_id=current_user.id,
        role="admin",
    )
    db.add(group_member)
    db.commit()

    return new_group


@router.post("/{group_id}/members")
def add_member(
    group_id: int,
    user_id: int,
    role: str = "member",
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Add a member to a group."""
    group = db.query(Group).filter(Group.id == group_id).first()
    if not group:
        raise HTTPException(status_code=404, detail="Group not found")

    # Check scope access
    scope = current_user.get_accessible_scope()
    if scope is not None:
        # Check if group is within user's scope
        group_in_scope = False
        if group.geographic_unit_id:
            for field, value in scope.items():
                if value and value == group.geographic_unit_id:
                    group_in_scope = True
                    break
        if not group_in_scope:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied to this group",
            )

    existing = db.query(GroupMember).filter(
        GroupMember.group_id == group_id,
        GroupMember.user_id == user_id
    ).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="User already in group",
        )

    group_member = GroupMember(
        group_id=group_id,
        user_id=user_id,
        role=role,
    )
    db.add(group_member)
    db.commit()
    db.refresh(group_member)
    return group_member


@router.delete("/{group_id}/members/{user_id}")
def remove_member(
    group_id: int,
    user_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Remove a member from a group."""
    group_member = db.query(GroupMember).filter(
        GroupMember.group_id == group_id,
        GroupMember.user_id == user_id
    ).first()
    if not group_member:
        raise HTTPException(status_code=404, detail="Member not found in group")

    # Check permissions
    if group_member.role == "admin":
        admin_count = db.query(GroupMember).filter(
            GroupMember.group_id == group_id,
            GroupMember.role == "admin"
        ).count()
        if admin_count <= 1:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot remove last admin from group",
            )

    db.delete(group_member)
    db.commit()
    return {"message": "Member removed from group"}


@router.get("/{group_id}/members")
def get_group_members(
    group_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Get all members of a group."""
    group = db.query(Group).filter(Group.id == group_id).first()
    if not group:
        raise HTTPException(status_code=404, detail="Group not found")

    # Check scope access
    scope = current_user.get_accessible_scope()
    if scope is not None:
        group_in_scope = False
        if group.geographic_unit_id:
            for field, value in scope.items():
                if value and value == group.geographic_unit_id:
                    group_in_scope = True
                    break
        if not group_in_scope:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied to this group",
            )

    members = db.query(GroupMember).filter(GroupMember.group_id == group_id).all()
    return members