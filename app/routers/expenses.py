from fastapi import APIRouter, Depends, HTTPException, Query, UploadFile, File
from sqlalchemy.orm import Session
from typing import List, Optional
from app.database import get_db
from app.models.expense import Bill, BillAttachment
from app.schemas.expense import (
    BillCreate, BillUpdate, BillResponse, BillListResponse,
    BillAttachmentSchema
)
from app.services.expense_service import ExpenseService
from app.services.wallet_service import WalletService
import os
from datetime import date, datetime
from uuid import UUID

router = APIRouter()

@router.post("/", response_model=BillResponse)
async def create_bill(
    bill: BillCreate,
    db: Session = Depends(get_db)
):
    """Create a new bill/expense"""
    service = ExpenseService(db)
    wallet_service = WalletService(db)
    
    # Create bill
    new_bill = service.create_bill(bill, company_id=2)
    
    # Create wallet transaction
    wallet_service.create_transaction_from_bill(new_bill)
    
    return new_bill

@router.get("/", response_model=BillListResponse)
async def list_bills(
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=100),
    executive_id: Optional[int] = None,
    branch_id: Optional[int] = None,
    tag_id: Optional[int] = None,
    transaction_type: Optional[str] = None,
    status: Optional[str] = None,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    search: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """List all bills with filters"""
    service = ExpenseService(db)
    return service.list_bills(
        company_id=2,
        page=page,
        page_size=page_size,
        executive_id=executive_id,
        branch_id=branch_id,
        tag_id=tag_id,
        transaction_type=transaction_type,
        status=status,
        start_date=start_date,
        end_date=end_date,
        search=search
    )

@router.get("/recent", response_model=List[BillResponse])
async def get_recent_bills(
    limit: int = Query(10, ge=1, le=50),
    executive_id: Optional[int] = None,
    db: Session = Depends(get_db)
):
    """Get recent bills"""
    service = ExpenseService(db)
    return service.get_recent_bills(
        company_id=2,
        limit=limit,
        executive_id=executive_id
    )

@router.get("/{bill_id}", response_model=BillResponse)
async def get_bill(
    bill_id: UUID,
    db: Session = Depends(get_db)
):
    """Get bill details by ID"""
    service = ExpenseService(db)
    bill = service.get_bill_by_id(bill_id, company_id=2)
    if not bill:
        raise HTTPException(status_code=404, detail="Bill not found")
    return bill

@router.put("/{bill_id}", response_model=BillResponse)
async def update_bill(
    bill_id: UUID,
    bill_update: BillUpdate,
    db: Session = Depends(get_db)
):
    """Update bill details"""
    service = ExpenseService(db)
    updated_bill = service.update_bill(bill_id, bill_update, company_id=2)
    if not updated_bill:
        raise HTTPException(status_code=404, detail="Bill not found")
    return updated_bill

@router.delete("/{bill_id}")
async def delete_bill(
    bill_id: UUID,
    db: Session = Depends(get_db)
):
    """Soft delete a bill"""
    service = ExpenseService(db)
    success = service.soft_delete_bill(bill_id, company_id=2)
    if not success:
        raise HTTPException(status_code=404, detail="Bill not found")
    return {"message": "Bill deleted successfully"}

@router.post("/{bill_id}/attachments")
async def upload_attachment(
    bill_id: UUID,
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    """Upload attachment to a bill"""
    service = ExpenseService(db)
    
    # Validate file
    allowed_types = ['image/jpeg', 'image/png', 'application/pdf']
    if file.content_type not in allowed_types:
        raise HTTPException(status_code=400, detail="File type not allowed")
    
    # Save file
    file_ext = file.filename.split('.')[-1]
    file_name = f"{bill_id}_{datetime.now().strftime('%Y%m%d%H%M%S')}.{file_ext}"
    file_path = f"uploads/bills/{file_name}"
    
    with open(file_path, "wb") as buffer:
        content = await file.read()
        buffer.write(content)
    
    # Create attachment record
    attachment = service.add_attachment(
        bill_id=bill_id,
        file_name=file.filename,
        file_path=file_path,
        file_type=file_ext.upper(),
        file_size=len(content),
        mime_type=file.content_type
    )
    
    return attachment
