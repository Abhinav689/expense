from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import date, datetime
from uuid import UUID
from decimal import Decimal

class BillAttachmentSchema(BaseModel):
    id: Optional[UUID] = None
    file_name: str
    file_path: str
    file_type: str
    file_size: Optional[int] = None
    mime_type: Optional[str] = None
    is_original: bool = False
    ocr_processed: bool = False
    uploaded_at: Optional[datetime] = None
    
    class Config:
        from_attributes = True

class BillCreate(BaseModel):
    bill_name: str = Field(..., max_length=500)
    bill_number: Optional[str] = None
    total_amount: float = Field(..., gt=0)
    subtotal: Optional[float] = 0.00
    tax_amount: Optional[float] = 0.00
    discount_amount: Optional[float] = 0.00
    bill_date: date
    due_date: Optional[date] = None
    transaction_type: str = "OUT"
    tag_id: Optional[int] = None
    custom_tag: Optional[str] = None
    description: Optional[str] = None
    remarks: Optional[str] = None
    vendor_name: Optional[str] = None
    vendor_gst: Optional[str] = None
    vendor_phone: Optional[str] = None
    vendor_email: Optional[str] = None
    executive_id: int
    branch_id: Optional[int] = None

class BillUpdate(BaseModel):
    bill_name: Optional[str] = None
    bill_number: Optional[str] = None
    total_amount: Optional[float] = None
    subtotal: Optional[float] = None
    tax_amount: Optional[float] = None
    discount_amount: Optional[float] = None
    bill_date: Optional[date] = None
    due_date: Optional[date] = None
    transaction_type: Optional[str] = None
    tag_id: Optional[int] = None
    custom_tag: Optional[str] = None
    status: Optional[str] = None
    description: Optional[str] = None
    remarks: Optional[str] = None
    vendor_name: Optional[str] = None
    vendor_gst: Optional[str] = None
    vendor_phone: Optional[str] = None
    vendor_email: Optional[str] = None

class BillResponse(BaseModel):
    id: UUID
    company_id: int
    branch_id: Optional[int]
    executive_id: int
    bill_name: str
    bill_number: Optional[str]
    total_amount: float
    subtotal: Optional[float]
    tax_amount: Optional[float]
    discount_amount: Optional[float]
    bill_date: date
    due_date: Optional[date]
    transaction_type: str
    tag_id: Optional[int]
    custom_tag: Optional[str]
    status: str
    description: Optional[str]
    remarks: Optional[str]
    vendor_name: Optional[str]
    vendor_gst: Optional[str]
    vendor_phone: Optional[str]
    vendor_email: Optional[str]
    is_scanned: bool
    ocr_confidence: Optional[float]
    attachments: List[BillAttachmentSchema] = []
    created_at: datetime
    updated_at: Optional[datetime]
    
    class Config:
        from_attributes = True

class BillListResponse(BaseModel):
    bills: List[BillResponse]
    total: int
    page: int
    page_size: int
    total_pages: int

class OCRScanResponse(BaseModel):
    success: bool
    extracted_data: Optional[dict] = None
    confidence: Optional[float] = None
    error: Optional[str] = None