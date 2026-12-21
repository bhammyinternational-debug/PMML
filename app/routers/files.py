"""File upload and download routes."""
import os
import uuid
from fastapi import APIRouter, Depends, File as FastAPIFile, UploadFile, HTTPException
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import File as FileModel, User
from ..auth import get_current_user

router = APIRouter(prefix="/files", tags=["Files"])

UPLOAD_DIR = "/tmp/uploads" if os.environ.get("VERCEL") else os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)


@router.post("/upload")
async def upload_file(
    file: UploadFile = FastAPIFile(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Upload a file (image, audio, video, document) and record metadata."""
    ext = os.path.splitext(file.filename or "")[1]
    unique_name = f"{uuid.uuid4().hex}{ext}"
    dest_path = os.path.join(UPLOAD_DIR, unique_name)

    content = await file.read()
    with open(dest_path, "wb") as f:
        f.write(content)

    db_file = FileModel(
        filename=file.filename or unique_name,
        file_path=f"/uploads/{unique_name}",
        file_type=file.content_type or "application/octet-stream",
        file_size=len(content),
        uploaded_by=current_user.id,
    )
    db.add(db_file)
    db.commit()
    db.refresh(db_file)

    return {
        "id": db_file.id,
        "filename": db_file.filename,
        "url": db_file.file_path,
        "file_type": db_file.file_type,
        "file_size": db_file.file_size,
    }
