from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, desc
from sqlalchemy.exc import IntegrityError
from typing import Optional, List
from datetime import date, datetime
from uuid import UUID
import os
from app.models.expense import Bill, BillAttachment, BillStatus
from app.models.executive import Executive
from app.models.company import Company
from app.models.tag import Tag
from app.schemas.tag import TagCreate
from app.services.tag_service import TagService
from app.services.executive_service import ExecutiveService
from app.schemas.expense import BillCreate, BillUpdate, BillResponse, BillListResponse
import math

class ExpenseService:
    def __init__(self, db: Session):
        self.db = db

    def _ensure_local_company(self, company_id: int) -> Company:
        """
        Ensure a local companies row exists for FK-linked inserts.
        """
        company = self.db.query(Company).filter(Company.id == company_id).first()
        if company:
            return company

        company = Company(id=company_id, name=f"Company {company_id}")
        self.db.add(company)
        try:
            self.db.commit()
        except IntegrityError:
            self.db.rollback()
        company = self.db.query(Company).filter(Company.id == company_id).first()
        if not company:
            raise ValueError(f"COMPANY_NOT_FOUND|Company with id '{company_id}' is not available")
        return company

    def _ensure_local_executive(self, executive_id: int, company_id: int) -> Executive:
        """
        Ensure a local executives row exists for FK-linked bill/tag inserts.
        """
        local_executive = self.db.query(Executive).filter(Executive.id == executive_id).first()
        if local_executive:
            return local_executive

        executive_service = ExecutiveService(self.db)
        remote_executive = executive_service.get_executive_from_bizwy_by_id(
            executive_id=executive_id,
            company_id=company_id,
        )
        if not remote_executive:
            raise ValueError(
                f"EXECUTIVE_NOT_FOUND|Executive with id '{executive_id}' not found in Bizwy/local data"
            )

        created = Executive(
            id=remote_executive.id,
            company_id=remote_executive.company_id or company_id,
            name=remote_executive.name,
            email=remote_executive.email,
            phone=remote_executive.phone,
            employee_code=remote_executive.employee_code,
            designation=remote_executive.designation,
            status=remote_executive.status or "ACTIVE",
        )
        self.db.add(created)
        try:
            self.db.commit()
        except IntegrityError:
            # Another request may have created this executive concurrently,
            # or remote profile fields (e.g., email) may violate local uniqueness.
            self.db.rollback()
            created.email = None
            created.employee_code = None
            self.db.add(created)
            try:
                self.db.commit()
            except IntegrityError:
                self.db.rollback()
        local_executive = self.db.query(Executive).filter(Executive.id == executive_id).first()
        if not local_executive:
            raise ValueError(
                f"EXECUTIVE_NOT_FOUND|Executive with id '{executive_id}' could not be synced locally"
            )
        return local_executive

    def _resolve_company_id(self, requested_company_id: int, executive_id: int) -> int:
        """
        Resolve company id from executive when possible.
        This avoids FK failures when API callers pass a valid executive from
        a company different from the hardcoded default.
        """
        executive_service = ExecutiveService(self.db)
        bizwy_enabled = bool(os.getenv("BIZWY_BASE_URL", "").strip())

        # Prefer Bizwy as the source of truth for executive ids.
        bizwy_executive = executive_service.get_executive_from_bizwy_by_id(
            executive_id=executive_id,
            company_id=requested_company_id,
        )
        if bizwy_executive:
            return bizwy_executive.company_id or requested_company_id

        # Local fallback for offline / partially available Bizwy environments.
        executive = self.db.query(Executive).filter(Executive.id == executive_id).first()
        if executive:
            return executive.company_id or requested_company_id

        # Optional safety fallback for production stability.
        fallback_executive_id = os.getenv("BIZWY_FALLBACK_EXECUTIVE_ID")
        if bizwy_enabled and fallback_executive_id:
            try:
                fallback_id = int(fallback_executive_id)
                fallback_exec = executive_service.get_executive_from_bizwy_by_id(
                    executive_id=fallback_id,
                    company_id=requested_company_id,
                )
                if fallback_exec:
                    return fallback_exec.company_id or requested_company_id
            except Exception:
                pass

        raise ValueError(
            f"EXECUTIVE_NOT_FOUND|Executive with id '{executive_id}' not found in Bizwy/local data"
        )
    
    def create_bill(self, bill_data: BillCreate, company_id: int) -> Bill:
        """Create a new bill"""
        company_id = self._resolve_company_id(company_id, bill_data.executive_id)
        self._ensure_local_company(company_id)
        self._ensure_local_executive(bill_data.executive_id, company_id)

        # Resolve category/tag from string category, tag id, and custom tag.
        tag_id = bill_data.tag_id
        normalized_category = (bill_data.category or "").strip()
        normalized_custom_tag = (bill_data.custom_tag or "").strip()
        tag_service = TagService(self.db)

        if normalized_category and not tag_id:
            if normalized_category.lower() == "other":
                if normalized_custom_tag:
                    # For "Other", create if missing, else reuse existing.
                    new_tag = tag_service.get_or_create_tag(
                        name=normalized_custom_tag,
                        company_id=company_id,
                        source="USER_CREATED",
                        executive_id=bill_data.executive_id,
                    )
                    tag_id = new_tag.id
                else:
                    # If "Other" is selected but no custom tag is provided,
                    # map to existing "Other" category.
                    other_tag = tag_service.get_or_create_tag(
                        name="Other",
                        company_id=company_id,
                        executive_id=bill_data.executive_id,
                    )
                    tag_id = other_tag.id
            else:
                # For regular categories, use Bizwy categories list as source and
                # map by name into local tags table.
                bizwy_tags = tag_service.list_tags_from_bizwy(
                    company_id=company_id,
                    include_inactive=False,
                    search=normalized_category,
                )
                normalized_input = normalized_category.lower()
                matched_bizwy_tag = next(
                    (
                        item
                        for item in bizwy_tags
                        if str(item.get("name", "")).strip().lower() == normalized_input
                    ),
                    None,
                )
                if not matched_bizwy_tag:
                    # Fuzzy fallback: allow simple partial matches like "food" -> "Food & Dining".
                    matched_bizwy_tag = next(
                        (
                            item
                            for item in bizwy_tags
                            if normalized_input in str(item.get("name", "")).strip().lower()
                            or str(item.get("name", "")).strip().lower() in normalized_input
                        ),
                        None,
                    )

                if matched_bizwy_tag:
                    local_tag = tag_service.get_or_create_tag(
                        name=str(matched_bizwy_tag.get("name")).strip(),
                        company_id=company_id,
                        source="PREDEFINED",
                        executive_id=bill_data.executive_id,
                    )
                    tag_id = local_tag.id
                else:
                    raise ValueError(
                        "CATEGORY_NOT_FOUND|"
                        f"Category '{normalized_category}' is not available in Bizwy tags. "
                        "Select 'Other' and pass custom_tag to create a new one."
                    )
        elif normalized_custom_tag and not tag_id:
            # Backward compatibility: old payloads using only custom_tag.
            new_tag = tag_service.create_tag(
                TagCreate(
                    name=normalized_custom_tag,
                    description=f"Auto-created from bill '{bill_data.bill_name}'",
                    source="USER_CREATED",
                    created_by_executive_id=bill_data.executive_id,
                    loggedin_user_id=bill_data.executive_id,
                ),
                company_id=company_id,
            )
            tag_id = new_tag.id

        if tag_id:
            tag = self.db.query(Tag).filter(
                Tag.id == tag_id,
                Tag.company_id == company_id,
                Tag.is_active == True,
            ).first()
            if not tag:
                raise ValueError(
                    f"TAG_INVALID|Tag with id '{tag_id}' is invalid for executive/company context"
                )
        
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
            custom_tag=normalized_custom_tag or None,
            description=bill_data.description,
            remarks=bill_data.remarks,
            vendor_name=bill_data.vendor_name,
            vendor_gst=bill_data.vendor_gst,
            vendor_phone=bill_data.vendor_phone,
            vendor_email=bill_data.vendor_email,
            created_by=bill_data.executive_id
        )
        
        self.db.add(new_bill)
        try:
            self.db.commit()
        except IntegrityError as exc:
            self.db.rollback()
            raise ValueError(
                "BILL_CREATE_FAILED|Bill could not be created due to invalid linked data"
            ) from exc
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