from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, desc
from typing import Optional, List
from datetime import date, datetime
from uuid import UUID
from app.models.expense import Bill, BillAttachment, BillStatus
from app.schemas.tag import TagCreate
from app.services.tag_service import TagService
from app.schemas.expense import BillCreate, BillUpdate, BillResponse, BillListResponse
import math

class ExpenseService:
    def __init__(self, db: Session):
        self.db = db
    
    def create_bill(self, bill_data: BillCreate, company_id: int) -> Bill:
        """Create a new bill"""
        # Handle custom tag creation
        tag_id = bill_data.tag_id
        if bill_data.custom_tag and not tag_id:
            # Create new tag through TagService (local DB + Bizwy sync)
            tag_service = TagService(self.db)
            new_tag = tag_service.create_tag(
                TagCreate(
                    name=bill_data.custom_tag.strip(),
                    description=f"Auto-created from bill '{bill_data.bill_name}'",
                    source="USER_CREATED",
                    created_by_executive_id=bill_data.executive_id,
                    loggedin_user_id=bill_data.executive_id,
                ),
                company_id=company_id,
            )
            tag_id = new_tag.id
        
        new_bill = Bill(
            company_id=company_id,
            branch_id=bill_data.branch_id,
            executive_id=bill_data.executive_id,
            bill_name=bill_data.bill_name,
            bill_number=bill_data.bill_number,
            total_amount=bill_data.total_amount,
            subtotal=bill_data.subtotal or 0.00,
            tax_amount=bill_data.tax_amount or 0.00,
            discount_amount=bill_data.discount_amount or 0.00,
            bill_date=bill_data.bill_date,
            due_date=bill_data.due_date,
            transaction_type=bill_data.transaction_type,
            tag_id=tag_id,
            custom_tag=bill_data.custom_tag,
            description=bill_data.description,
            remarks=bill_data.remarks,
            vendor_name=bill_data.vendor_name,
            vendor_gst=bill_data.vendor_gst,
            vendor_phone=bill_data.vendor_phone,
            vendor_email=bill_data.vendor_email,
            created_by=bill_data.executive_id
        )
        
        self.db.add(new_bill)
        self.db.commit()
        self.db.refresh(new_bill)
        return new_bill
    
    def list_bills(
        self,
        company_id: int,
        page: int = 1,
        page_size: int = 10,
        executive_id: Optional[int] = None,
        branch_id: Optional[int] = None,
        tag_id: Optional[int] = None,
        transaction_type: Optional[str] = None,
        status: Optional[str] = None,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None,
        search: Optional[str] = None
    ) -> BillListResponse:
        """List bills with filters and pagination"""
        query = self.db.query(Bill).filter(
            Bill.company_id == company_id,
            Bill.deleted_at.is_(None)
        )
        
        # Apply filters
        if executive_id:
            query = query.filter(Bill.executive_id == executive_id)
        if branch_id:
            query = query.filter(Bill.branch_id == branch_id)
        if tag_id:
            query = query.filter(Bill.tag_id == tag_id)
        if transaction_type:
            query = query.filter(Bill.transaction_type == transaction_type)
        if status:
            query = query.filter(Bill.status == status)
        if start_date:
            query = query.filter(Bill.bill_date >= start_date)
        if end_date:
            query = query.filter(Bill.bill_date <= end_date)
        if search:
            query = query.filter(
                or_(
                    Bill.bill_name.ilike(f"%{search}%"),
                    Bill.bill_number.ilike(f"%{search}%"),
                    Bill.vendor_name.ilike(f"%{search}%")
                )
            )
        
        # Get total count
        total = query.count()
        total_pages = math.ceil(total / page_size) if total > 0 else 0
        
        # Paginate
        bills = query.order_by(desc(Bill.created_at)) \
                     .offset((page - 1) * page_size) \
                     .limit(page_size) \
                     .all()
        
        return BillListResponse(
            bills=bills,
            total=total,
            page=page,
            page_size=page_size,
            total_pages=total_pages
        )
    
    def get_bill_by_id(self, bill_id: UUID, company_id: int) -> Optional[Bill]:
        """Get bill by ID"""
        return self.db.query(Bill).filter(
            Bill.id == bill_id,
            Bill.company_id == company_id,
            Bill.deleted_at.is_(None)
        ).first()
    
    def update_bill(self, bill_id: UUID, bill_update: BillUpdate, company_id: int) -> Optional[Bill]:
        """Update bill details"""
        bill = self.get_bill_by_id(bill_id, company_id)
        if not bill:
            return None
        
        update_data = bill_update.dict(exclude_unset=True)
        for key, value in update_data.items():
            setattr(bill, key, value)
        
        bill.updated_at = datetime.utcnow()
        self.db.commit()
        self.db.refresh(bill)
        return bill
    
    def soft_delete_bill(self, bill_id: UUID, company_id: int) -> bool:
        """Soft delete a bill"""
        bill = self.get_bill_by_id(bill_id, company_id)
        if not bill:
            return False
        
        bill.deleted_at = datetime.utcnow()
        self.db.commit()
        return True
    
    def get_recent_bills(
        self,
        company_id: int,
        limit: int = 10,
        executive_id: Optional[int] = None
    ) -> List[Bill]:
        """Get recent bills"""
        query = self.db.query(Bill).filter(
            Bill.company_id == company_id,
            Bill.deleted_at.is_(None)
        )
        
        if executive_id:
            query = query.filter(Bill.executive_id == executive_id)
        
        return query.order_by(desc(Bill.created_at)).limit(limit).all()
    
    def add_attachment(
        self,
        bill_id: UUID,
        file_name: str,
        file_path: str,
        file_type: str,
        file_size: int,
        mime_type: str
    ) -> BillAttachment:
        """Add attachment to bill"""
        attachment = BillAttachment(
            bill_id=bill_id,
            file_name=file_name,
            file_path=file_path,
            file_type=file_type,
            file_size=file_size,
            mime_type=mime_type,
            is_original=True
        )
        
        self.db.add(attachment)
        self.db.commit()
        self.db.refresh(attachment)
        return attachment