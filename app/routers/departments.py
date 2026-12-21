"""Department management routes."""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import User, Department
from ..auth import get_current_user

router = APIRouter(prefix="/departments", tags=["Departments"])


@router.get("/all")
def get_all_departments(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Get all active departments."""
    departments = db.query(Department).filter(Department.is_active == True).all()
    return departments


@router.get("/{department_id}")
def get_department(
    department_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Get department details."""
    department = db.query(Department).filter(Department.id == department_id).first()
    if not department:
        raise HTTPException(status_code=404, detail="Department not found")
    return department


@router.post("/create")
def create_department(
    name_ur: str,
    name_en: str = None,
    description: str = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Create a new department (Central Admin only)."""
    if current_user.role != "central":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only Central Admin can create departments",
        )

    if not name_ur:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Department name (Urdu) is required",
        )

    existing = db.query(Department).filter(Department.name_ur == name_ur).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Department already exists",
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


@router.put("/{department_id}")
def update_department(
    department_id: int,
    name_ur: str = None,
    name_en: str = None,
    description: str = None,
    is_active: bool = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Update department."""
    if current_user.role != "central":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only Central Admin can update departments",
        )

    department = db.query(Department).filter(Department.id == department_id).first()
    if not department:
        raise HTTPException(status_code=404, detail="Department not found")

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


@router.delete("/{department_id}")
def deactivate_department(
    department_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Deactivate department (Central Admin only)."""
    if current_user.role != "central":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only Central Admin can deactivate departments",
        )

    department = db.query(Department).filter(Department.id == department_id).first()
    if not department:
        raise HTTPException(status_code=404, detail="Department not found")

    department.is_active = False
    db.commit()
    db.refresh(department)
    return {"message": "Department deactivated", "department": department}