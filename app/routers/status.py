"""Status and membership workflow routes."""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import User, Member, MembershipStatusHistory, UserAuditLog
from ..auth import get_current_user
from ..crud.base import CRUDMember

router = APIRouter(prefix="/status", tags=["Status"])


@router.post("/change-status")
def change_member_status(
    member_id: int,
    new_status: str,
    reason: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Change member status with approval workflow."""
    member = db.query(Member).filter(Member.id == member_id).first()
    if not member:
        raise HTTPException(status_code=404, detail="Member not found")

    # Check permissions
    scope = current_user.get_accessible_scope()
    if scope is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only District Leadership and higher can change member status",
        )

    previous_status = member.status
    member.status = new_status

    # Create status history
    history = MembershipStatusHistory(
        member_id=member_id,
        previous_status=previous_status,
        new_status=new_status,
        reason=reason,
        changed_by=current_user.id,
        approval_chain={"approved_by": current_user.id},
    )
    db.add(history)

    # Log the action
    log_entry = UserAuditLog(
        user_id=current_user.id,
        action=f"changed_member_status_{new_status}",
        details=f"Changed status from {previous_status} to {new_status}. Reason: {reason}",
    )
    db.add(log_entry)

    db.commit()
    db.refresh(member)

    return {
        "message": "Status changed successfully",
        "status": new_status,
        "member": member,
        "history": history,
        "audit_log": log_entry,
    }


@router.get("/{member_id}/history")
def get_member_status_history(
    member_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Get status history of a member."""
    member = db.query(Member). filter(Member.id == member_id).first()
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

    history = db.query(MembershipStatusHistory).filter(MembershipStatusHistory.member_id == member_id).all()
    return history