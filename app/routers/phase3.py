"""Phase 3 routes: Block code database, CNIC/voter search, and PDF/OCR import."""
from typing import Optional
from fastapi import APIRouter, Depends, File as FastAPIFile, Form, UploadFile, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session
from sqlalchemy import or_

from ..database import get_db
from ..models import VoterRecord, User
from ..auth import get_current_user

router = APIRouter(prefix="/phase3", tags=["Phase 3 - Voter & Block Code"])


class VoterCreate(BaseModel):
    cnic: str
    block_code: str
    full_name_ur: str
    father_name_ur: Optional[str] = None
    address_ur: Optional[str] = None
    polling_station_ur: Optional[str] = None


@router.post("/voters/add", status_code=status.HTTP_201_CREATED)
def add_voter(
    payload: VoterCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Add a voter / block code record (Central/Provincial/District Admin)."""
    if current_user.role not in ("central", "provincial", "district"):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized")

    existing = db.query(VoterRecord).filter(VoterRecord.cnic == payload.cnic).first()
    if existing:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="CNIC already exists")

    voter = VoterRecord(
        cnic=payload.cnic,
        block_code=payload.block_code,
        full_name_ur=payload.full_name_ur,
        father_name_ur=payload.father_name_ur,
        address_ur=payload.address_ur,
        polling_station_ur=payload.polling_station_ur,
    )
    db.add(voter)
    db.commit()
    db.refresh(voter)
    return {"id": voter.id, "cnic": voter.cnic, "block_code": voter.block_code}


@router.get("/voters/search")
def search_voters(
    q: str = "",
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Search voter records by CNIC, block code, or name."""
    query = db.query(VoterRecord)
    if q:
        like = f"%{q}%"
        query = query.filter(
            or_(
                VoterRecord.cnic.ilike(like),
                VoterRecord.block_code.ilike(like),
                VoterRecord.full_name_ur.ilike(like),
            )
        )
    rows = query.limit(50).all()
    return [
        {
            "id": v.id,
            "cnic": v.cnic,
            "block_code": v.block_code,
            "full_name_ur": v.full_name_ur,
            "father_name_ur": v.father_name_ur,
            "address_ur": v.address_ur,
            "polling_station_ur": v.polling_station_ur,
        }
        for v in rows
    ]


@router.post("/import-pdf")
async def import_pdf(
    file: UploadFile = FastAPIFile(...),
    current_user: User = Depends(get_current_user),
):
    """Upload a PDF/text file for text extraction."""
    if current_user.role not in ("central", "provincial", "district"):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized")

    content = await file.read()
    return {
        "filename": file.filename,
        "size_bytes": len(content),
        "status": "received",
        "message": "فائل موصول ہو گئی ہے (مکمل OCR/PDF پارسنگ کے لیے pypdf/tesseract انسٹال کریں)",
    }


import csv
import io


@router.post("/voters/import-csv")
async def import_voters_csv(
    block_code: str = Form(...),
    file: UploadFile = FastAPIFile(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Bulk import voter records for a block_code, rewriting existing records for that block_code."""
    if current_user.role not in ("central", "provincial", "district"):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized")

    block_code = block_code.strip()
    # Rewrite: remove existing records for this block_code so it is never duplicated
    deleted = db.query(VoterRecord).filter(VoterRecord.block_code == block_code).delete()

    raw = await file.read()
    text = raw.decode("utf-8-sig", errors="replace")
    reader = csv.DictReader(io.StringIO(text))

    imported = 0
    skipped = 0
    for row in reader:
        cnic = (row.get("cnic") or "").strip()
        full_name_ur = (row.get("full_name_ur") or "").strip()
        if not cnic or not full_name_ur:
            skipped += 1
            continue
        if db.query(VoterRecord).filter(VoterRecord.cnic == cnic).first():
            skipped += 1
            continue
        db.add(
            VoterRecord(
                cnic=cnic,
                block_code=block_code,
                full_name_ur=full_name_ur,
                father_name_ur=(row.get("father_name_ur") or "").strip() or None,
                address_ur=(row.get("address_ur") or "").strip() or None,
                polling_station_ur=(row.get("polling_station_ur") or "").strip() or None,
            )
        )
        imported += 1

    db.commit()
    return {"block_code": block_code, "rewritten_old": deleted, "imported": imported, "skipped": skipped}
