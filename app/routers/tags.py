from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from app.database import get_db
from app.schemas.tag import TagCreate, TagUpdate, TagResponse
from app.services.tag_service import TagService

router = APIRouter()

@router.get("/", response_model=List[TagResponse])
async def list_tags(
    include_inactive: bool = False,
    use_bizwy: bool = False,
    db: Session = Depends(get_db)
):
    """List all tags/categories"""
    service = TagService(db)
    if use_bizwy:
        return service.list_tags_from_bizwy(company_id=2, include_inactive=include_inactive)
    return service.list_tags(
        company_id=2,
        include_inactive=include_inactive,
        sort_by="id",
        sort_order="asc",
    )

@router.post("/", response_model=TagResponse)
async def create_tag(
    tag: TagCreate,
    db: Session = Depends(get_db)
):
    """Create a new tag/category"""
    service = TagService(db)
    try:
        return service.create_tag(tag, company_id=2)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

@router.get("/{tag_id}", response_model=TagResponse)
async def get_tag(
    tag_id: int,
    db: Session = Depends(get_db)
):
    """Get tag details"""
    service = TagService(db)
    tag = service.get_tag_by_id(tag_id, company_id=2)
    if not tag:
        raise HTTPException(status_code=404, detail="Tag not found")
    return tag

@router.put("/{tag_id}", response_model=TagResponse)
async def update_tag(
    tag_id: int,
    tag_update: TagUpdate,
    db: Session = Depends(get_db)
):
    """Update tag details"""
    service = TagService(db)
    try:
        updated_tag = service.update_tag(tag_id, tag_update, company_id=2)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    if not updated_tag:
        raise HTTPException(status_code=404, detail="Tag not found")
    return updated_tag

@router.delete("/{tag_id}")
async def delete_tag(
    tag_id: int,
    db: Session = Depends(get_db)
):
    """Delete a tag (soft delete)"""
    service = TagService(db)
    success = service.delete_tag(tag_id, company_id=2)
    if not success:
        raise HTTPException(status_code=404, detail="Tag not found")
    return {"message": "Tag deleted successfully"}