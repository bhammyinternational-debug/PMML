"""Group messaging routes."""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import User, Group, Message, MessageReaction, MessageMention, MessagePin, MessageFile
from ..auth import get_current_user
from ..crud.base import CRUDMessage

router = APIRouter(prefix="/messages", tags=["Messages"])


@router.get("/{group_id}")
def get_messages(
    group_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    skip: int = 0,
    limit: int = 100,
):
    """Get messages for a group."""
    group = db.query(Group).filter(Group.id == group_id).first()
    if not group:
        raise HTTPException(status_code=404, detail="Group not found")

    # Check scope access
    scope = current_user.get_accessible_scope()
    if scope is not None:
        # Check if group is within user's scope
        if group.geographic_unit_id:
            unit_in_scope = False
            for field, value in scope.items():
                if value and value == group.geographic_unit_id:
                    user_in_scope = True
                    break
            if not user_in_scope:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Access denied to this group",
                )

    messages = db.query(Message).filter(
        Message.group_id == group_id,
        Message.deleted_at.is_(None)
    ).order_by(Message.created_at.desc()).offset(skip).limit(limit).all()

    return messages


@router.post("/send")
def send_message(
    group_id: int,
    content: str,
    media_url: str = None,
    media_type: str = None,
    reply_to_id: int = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Send a message in a group."""
    group = db.query(Group).filter(Group.id == group_id).first()
    if not group:
        raise HTTPException(status_code=404, detail="Group not found")

    # Check scope access (same as get_messages)
    scope = current_user.get_accessible_scope()
    if scope is not None:
        if group.geographic_unit_id:
            unit_in_scope = False
            for field, value in scope.items():
                if value and value == group.geographic_unit_id:
                    user_in_scope = True
                    break
            if not user_in_scope:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Access denied to this group",
                )

    message = CRUDMessage.create_message(
        db=db,
        group_id=group_id,
        sender_id=current_user.id,
        content=content,
        media_url=media_url,
        media_type=media_type,
        reply_to_id=reply_to_id,
    )
    return message


@router.post("/{message_id}/react")
def react_to_message(
    message_id: int,
    emoji: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """React to a message."""
    message = db.query(Message).filter(Message.id == message_id).first()
    if not message:
        raise HTTPException(status_code=404, detail="Message not found")

    # Check if message is deleted
    if message.deleted_at:
        raise HTTPException(status_code=400, detail="Cannot react to deleted message")

    # Check scope access
    scope = current_user.get_accessible_scope()
    if scope is not None:
        # Check if message's group is within user's scope
        if message.group.geographic_unit_id:
            unit_in_scope = False
            for field, value in scope.items():
                if value and value == message.group.geographic_unit_id:
                    user_in_scope = True
                    break
            if not user_in_scope:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Access denied to this message",
                )

    # Create reaction
    reaction = CRUDMessage.create_reaction(
        db=db,
        message_id=message_id,
        user_id=current_user.id,
        emoji=emoji,
    )
    return reaction


@router.post("/{message_id}/mention")
def mention_user(
    message_id: int,
    user_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Mention a user in a message."""
    message = db.query(Message).filter(Message.id == message_id).first()
    if not message:
        raise HTTPException(status_code=404, detail="Message not found")

    if message.deleted_at:
        raise HTTPException(status_code=400, detail="Cannot mention in deleted message")

    # Check scope access
    scope = current_user.get_accessible_scope()
    if scope is not None:
        if message.group.geographic_unit_id:
            unit_in_scope = False
            for field, value in scope.items():
                if value and value == message.group.geographic_unit_id:
                    user_in_scope = True
                    break
            if not user_in_scope:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Access denied to this message",
                )

    mention = db.query(MessageMention).filter(
        MessageMention.message_id == message_id,
        MessageMention.user_id == user_id
    ).first()

    if mention:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="User already mentioned in this message",
        )

    mention = CRUDMessage.create_mention(
        db=db,
        message_id=message_id,
        user_id=user_id,
    )
    return mention


@router.post("/{message_id}/pin")
def pin_message(
    message_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Pin a message."""
    message = db.query(Message).filter(Message.id == message_id).first()
    if not message:
        raise HTTPException(status_code=404, detail="Message not found")

    if message.deleted_at:
        raise HTTPException(status_code=400, detail="Cannot pin deleted message")

    # Check scope access
    scope = current_user.get_accessible_scope()
    if scope is not None:
        if message.group.geographic_unit_id:
            unit_in_scope = False
            for field, value in scope.items():
                if value and value == message.group.geographic_unit_id:
                    user_in_scope = True
                    break
            if not user_in_scope:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Access denied to this message",
                )

    pin = CRUDMessage.create_pin(
        db=db,
        message_id=message_id,
        pinned_by=current_user.id,
    )
    return pin


@router.post("/{message_id}/file")
def upload_file(
    message_id: int,
    file_url: str,
    mime_type: str,
    file_size: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Upload file to a message."""
    message = db.query(Message).filter(Message.id == message_id).first()
    if not message:
        raise HTTPException(status_code=404, detail="Message not found")

    file = CRUDMessage.create_file(
        db=db,
        message_id=message_id,
        file_url=file_url,
        mime_type=mime_type,
        file_size=file_size,
        uploaded_by=current_user.id,
    )
    return file