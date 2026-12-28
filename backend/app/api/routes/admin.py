"""Admin monitoring routes: activity logs, data sources, upload history."""
from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import require_roles
from app.core.database import get_db
from app.models.entities import ActivityLog, DataSource, UploadBatch, User

router = APIRouter(prefix="/admin", tags=["Admin"])


@router.get("/activity")
def list_activity_logs(
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
    _admin: User = Depends(require_roles("admin")),
):
    logs = db.query(ActivityLog).order_by(ActivityLog.created_at.desc()).limit(limit).all()
    return [
        {
            "id": l.id,
            "user_id": l.user_id,
            "action": l.action,
            "entity_type": l.entity_type,
            "entity_id": l.entity_id,
            "details": l.details_json,
            "created_at": l.created_at.isoformat(),
        }
        for l in logs
    ]


@router.get("/data-sources")
def list_data_sources(
    db: Session = Depends(get_db),
    _admin: User = Depends(require_roles("admin")),
):
    sources = db.query(DataSource).order_by(DataSource.created_at.desc()).all()
    return [
        {
            "id": s.id,
            "name": s.name,
            "source_type": s.source_type,
            "description": s.description,
            "is_verified": s.is_verified,
            "last_synced_at": s.last_synced_at.isoformat() if s.last_synced_at else None,
        }
        for s in sources
    ]


@router.get("/upload-batches")
def list_upload_batches(
    db: Session = Depends(get_db),
    _admin: User = Depends(require_roles("admin")),
):
    batches = db.query(UploadBatch).order_by(UploadBatch.created_at.desc()).limit(50).all()
    return [
        {
            "id": b.id,
            "filename": b.filename,
            "file_type": b.file_type,
            "total_rows": b.total_rows,
            "valid_rows": b.valid_rows,
            "skipped_duplicates": b.skipped_duplicates,
            "error_rows": b.error_rows,
            "status": b.status,
            "validation_summary": b.validation_summary_json,
            "created_at": b.created_at.isoformat(),
        }
        for b in batches
    ]
