"""Geographic hierarchy management routes."""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import User, GeographicUnit
from ..auth import get_current_user
from ..crud.base import CRUDGeographicUnit

router = APIRouter(prefix="/hierarchy", tags=["Geographic Hierarchy"])


@router.get("/public")
def get_public_units(db: Session = Depends(get_db)):
    """Public endpoint for signup location dropdowns."""
    units = db.query(GeographicUnit).filter(GeographicUnit.is_active == True).all()
    return [
        {
            "id": u.id,
            "name_ur": u.name_ur,
            "name_en": u.name_en,
            "level": u.level,
            "parent_id": u.parent_id,
        }
        for u in units
    ]


def get_admin_or_higher(current_user: User = Depends(get_current_user)):
    """Dependency to check if user is Central Admin or Provincial Admin."""
    allowed_roles = ["central", "provincial"]
    if current_user.role not in allowed_roles:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Insufficient permissions to manage hierarchy",
        )
    return current_user


@router.post("/create")
def create_unit(
    name_ur: str,
    level: str,
    parent_id: int = None,
    name_en: str = None,
    current_user: User = Depends(get_admin_or_higher),
    db: Session = Depends(get_db),
):
    """Create a new geographic unit."""
    # Validate parent_id if provided
    if parent_id:
        parent = db.query(GeographicUnit).filter(GeographicUnit.id == parent_id).first()
        if not parent:
            raise HTTPException(status_code=404, detail="Parent unit not found")

    # Prevent duplicate unit at same level
    dup = db.query(GeographicUnit).filter(
        GeographicUnit.name_ur == name_ur,
        GeographicUnit.level == level,
        GeographicUnit.parent_id == parent_id,
    ).first()
    if dup:
        raise HTTPException(status_code=400, detail="یہ تنظیمی یونٹ پہلے سے موجود ہے")

    new_unit = GeographicUnit(
        name_ur=name_ur,
        name_en=name_en,
        level=level,
        parent_id=parent_id,
        is_active=True,
    )
    db.add(new_unit)
    db.commit()
    db.refresh(new_unit)
    return new_unit


@router.get("/all")
def get_all_units(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Get all geographic units (accessible based on scope)."""
    scope = current_user.get_accessible_scope()
    if scope is None:
        # Central admin - see all
        return db.query(GeographicUnit).all()

    # Filter based on user's assigned units
    units = []
    for field, value in scope.items():
        if value:
            unit = db.query(GeographicUnit).filter(GeographicUnit.id == value).first()
            if unit:
                units.append(unit)
    return units


@router.get("/{unit_id}")
def get_unit(
    unit_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Get a specific geographic unit."""
    unit = db.query(GeographicUnit).filter(GeographicUnit.id == unit_id).first()
    if not unit:
        raise HTTPException(status_code=404, detail="Geographic unit not found")

    # Check access permissions
    scope = current_user.get_accessible_scope()
    if scope is None:
        return unit  # Central admin can access all

    # Check if unit is within user's scope
    accessible_ids = [v for v in scope.values() if v]
    if unit_id not in accessible_ids:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied to this geographic unit",
        )
    return unit


@router.get("/level/{level}")
def get_units_by_level(
    level: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Get all units at a specific level."""
    scope = current_user.get_accessible_scope()
    if scope is None:
        units = db.query(GeographicUnit).filter(GeographicUnit.level == level).all()
    else:
        units = []
        for field, value in scope.items():
            if value:
                unit = db.query(GeographicUnit).filter(
                    GeographicUnit.id == value,
                    GeographicUnit.level == level
                ).first()
                if unit:
                    units.append(unit)
    return units


@router.put("/{unit_id}")
def update_unit(
    unit_id: int,
    name_ur: str = None,
    level: str = None,
    parent_id: int = None,
    name_en: str = None,
    is_active: bool = None,
    current_user: User = Depends(get_admin_or_higher),
    db: Session = Depends(get_db),
):
    """Update a geographic unit."""
    unit = db.query(GeographicUnit).filter(GeographicUnit.id == unit_id).first()
    if not unit:
        raise HTTPException(status_code=404, detail="Geographic unit not found")

    if name_ur is not None:
        unit.name_ur = name_ur
    if level is not None:
        unit.level = level
    if parent_id is not None:
        unit.parent_id = parent_id
    if name_en is not None:
        unit.name_en = name_en
    if is_active is not None:
        unit.is_active = is_active

    db.commit()
    db.refresh(unit)
    return unit


@router.delete("/{unit_id}")
def deactivate_unit(
    unit_id: int,
    current_user: User = Depends(get_admin_or_higher),
    db: Session = Depends(get_db),
):
    """Deactivate a geographic unit (soft delete)."""
    unit = db.query(GeographicUnit).filter(GeographicUnit.id == unit_id).first()
    if not unit:
        raise HTTPException(status_code=404, detail="Geographic unit not found")

    unit.is_active = False
    db.commit()
    db.refresh(unit)
    return unit


@router.get("/children/{parent_id}")
def get_children(
    parent_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Get child units of a parent."""
    children = db.query(GeographicUnit).filter(GeographicUnit.parent_id == parent_id).all()
    return children
