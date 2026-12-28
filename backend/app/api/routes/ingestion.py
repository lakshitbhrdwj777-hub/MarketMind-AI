"""Admin manual CSV/Excel upload and extensible connector registry routes."""
from __future__ import annotations

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from sqlalchemy.orm import Session

from app.api.deps import require_roles
from app.core.database import get_db
from app.ingestion.connectors import connector_registry
from app.ingestion.file_processor import (
    IngestionValidationError,
    load_dataframe_from_bytes,
    validate_and_ingest_dataframe,
)
from app.models.entities import User
from app.services.audit import log_activity

router = APIRouter(prefix="/ingestion", tags=["Data Ingestion"])


@router.post("/upload")
async def upload_catalog_file(
    file: UploadFile = File(...),
    commit: bool = Query(True, description="Set false for dry-run validation preview"),
    db: Session = Depends(get_db),
    admin: User = Depends(require_roles("admin")),
):
    content = await file.read()
    try:
        df, file_type = load_dataframe_from_bytes(file.filename or "", content)
    except IngestionValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    result = validate_and_ingest_dataframe(
        db=db,
        df=df,
        filename=file.filename or "upload",
        file_type=file_type,
        uploaded_by_id=admin.id,
        commit_to_db=commit,
    )
    log_activity(
        db,
        action="dataset_uploaded" if commit else "dataset_validated",
        user_id=admin.id,
        entity_type="upload_batch",
        entity_id=result["batch_id"],
        details={"filename": result["filename"], "inserted": result["inserted_products"]},
    )
    db.commit()
    return result


@router.get("/connectors")
def list_external_connectors(_admin: User = Depends(require_roles("admin"))):
    return {"connectors": connector_registry.list_connectors()}
