"""Authentication routes: register, login, profile."""
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ..config import settings
from ..database import get_db
from ..models import User, Member
from ..auth import hash_password, verify_password, create_access_token, get_current_user

router = APIRouter(prefix="/auth", tags=["Authentication"])


class RegisterRequest(BaseModel):
    username: str
    password: str
    full_name_ur: str
    mobile: Optional[str] = None
    uc_id: Optional[int] = None


class LoginRequest(BaseModel):
    username: str
    password: str


@router.post("/register", status_code=status.HTTP_201_CREATED)
def register(
    payload: RegisterRequest,
    db: Session = Depends(get_db),
):
    """Register a new user with a member profile."""
    username = payload.username
    password = payload.password
    full_name_ur = payload.full_name_ur
    mobile = payload.mobile
    # Check if user already exists
    existing_user = db.query(User).filter(User.username == username).first()
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Username already registered",
        )

    # Check if membership number already exists
    # Use a deterministic membership number
    membership_number = f"PMML-{username.upper()}"
    existing_member = db.query(Member).filter(Member.membership_number == membership_number).first()
    if existing_member:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Membership number already exists",
        )

    # Hash password
    hashed_password = hash_password(password)

    # Create user
    new_user = User(
        username=username,
        password_hash=hashed_password,
        role="other",  # Default role; upgraded later by admin
        is_active=True,
    )
    db.add(new_user)
    db.flush()  # Get the user ID

    # Create member profile
    new_member = Member(
        user_id=new_user.id,
        membership_number=membership_number,
        full_name_ur=full_name_ur,
        mobile=mobile,
        status="Pending Approval",
    )
    db.add(new_member)
    db.flush()

    if payload.uc_id:
        from ..models import Assignment, MemberCategory
        worker_cat = db.query(MemberCategory).filter(MemberCategory.name_en == "Workers").first()
        if worker_cat:
            db.add(
                Assignment(
                    member_id=new_member.id,
                    category_id=worker_cat.id,
                    geographic_unit_id=payload.uc_id,
                    position_ur="کارکن",
                    is_primary=True,
                )
            )

    db.commit()

    # Create JWT token
    access_token = create_access_token(data={"sub": str(new_user.id)})

    return {
        "message": "User registered successfully. Pending admin approval.",
        "access_token": access_token,
        "token_type": "bearer",
        "user_id": new_user.id,
        "membership_number": membership_number,
    }


@router.post("/login")
def login(
    payload: LoginRequest,
    db: Session = Depends(get_db),
):
    """Login and get JWT token."""
    user = db.query(User).filter(User.username == payload.username).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is deactivated",
        )

    if user.member_profile and user.member_profile.status == "Pending Approval":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="آپ کا اکاؤنٹ ابھی ایڈمن کی منظوری کا منتظر ہے",
        )

    access_token = create_access_token(data={"sub": str(user.id)})

    from ..models import UserAuditLog
    db.add(UserAuditLog(user_id=user.id, action="LOGIN", details=f"User {user.username} logged in"))
    db.commit()

    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user_id": user.id,
        "role": user.role,
    }


@router.get("/me")
def get_me(
    current_user: User = Depends(get_current_user),
):
    """Get current user profile."""
    member = current_user.member_profile if hasattr(current_user, 'member_profile') else None
    return {
        "id": current_user.id,
        "username": current_user.username,
        "role": current_user.role,
        "is_active": current_user.is_active,
        "member_id": member.id if member else None,
        "membership_number": member.membership_number if member else None,
        "full_name_ur": member.full_name_ur if member else None,
        "mobile": member.mobile if member else None,
        "status": member.status if member else None,
    }


@router.post("/logout")
def logout():
    """Logout endpoint (client removes token)."""
    return {"message": "Successfully logged out"}


class PasswordResetRequest(BaseModel):
    username: str
    new_password: str


@router.post("/reset-password")
def reset_password(
    payload: PasswordResetRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Reset a user's password (Central Admin or the user themselves)."""
    if current_user.role != "central" and current_user.username != payload.username:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to reset this password",
        )
    user = db.query(User).filter(User.username == payload.username).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    user.password_hash = hash_password(payload.new_password)
    db.commit()
    return {"message": "پاس ورڈ کامیابی سے تبدیل کر دیا گیا"}