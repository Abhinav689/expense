from pydantic import BaseModel, Field, AliasChoices, ConfigDict, field_validator
from typing import Optional, List
from datetime import date, datetime
from uuid import UUID
import re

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
    model_config = ConfigDict(populate_by_name=True, extra="ignore")

    company_id: Optional[int] = Field(
        default=None,
        validation_alias=AliasChoices(
            "company_id",
            "companyId",
            "user_company_id",
            "userCompanyID",
            "company",
        ),
    )
    bill_name: str = Field(..., max_length=500, validation_alias=AliasChoices("bill_name", "billName"))
    bill_number: Optional[str] = Field(default=None, validation_alias=AliasChoices("bill_number", "billNumber"))
    total_amount: float = Field(..., gt=0, validation_alias=AliasChoices("total_amount", "totalAmount"))
    subtotal: Optional[float] = Field(default=0.00)
    tax_amount: Optional[float] = Field(default=0.00, validation_alias=AliasChoices("tax_amount", "taxAmount"))
    discount_amount: Optional[float] = Field(default=0.00, validation_alias=AliasChoices("discount_amount", "discountAmount"))
    bill_date: date = Field(..., validation_alias=AliasChoices("bill_date", "billDate"))
    due_date: Optional[date] = Field(default=None, validation_alias=AliasChoices("due_date", "dueDate"))
    transaction_type: str = Field(default="OUT", validation_alias=AliasChoices("transaction_type", "transactionType"))
    category: Optional[str] = None
    tag_id: Optional[int] = Field(default=None, validation_alias=AliasChoices("tag_id", "tagId"))
    custom_tag: Optional[str] = Field(default=None, validation_alias=AliasChoices("custom_tag", "customTag"))
    description: Optional[str] = None
    remarks: Optional[str] = None
    vendor_name: Optional[str] = Field(default=None, validation_alias=AliasChoices("vendor_name", "vendorName"))
    vendor_gst: Optional[str] = Field(default=None, validation_alias=AliasChoices("vendor_gst", "vendorGst"))
    vendor_phone: Optional[str] = Field(default=None, validation_alias=AliasChoices("vendor_phone", "vendorPhone"))
    vendor_email: Optional[str] = Field(default=None, validation_alias=AliasChoices("vendor_email", "vendorEmail"))
    executive_id: Optional[int] = Field(
        default=None,
        validation_alias=AliasChoices(
            "executive_id",
            "executiveId",
            "user_id",
            "userId",
            "loggedin_user_id",
        ),
    )
    branch_id: Optional[int] = Field(default=None, validation_alias=AliasChoices("branch_id", "branchId"))

    @field_validator("bill_date", "due_date", mode="before")
    @classmethod
    def parse_dates(cls, value):
        if value in (None, ""):
            return None
        if isinstance(value, date):
            return value
        if isinstance(value, str):
            raw = value.strip()
            # Accept dd/mm/yyyy and dd-mm-yyyy from frontend.
            for fmt in ("%d/%m/%Y", "%d-%m-%Y", "%Y-%m-%d"):
                try:
                    return datetime.strptime(raw, fmt).date()
                except ValueError:
                    continue
        return value

    @field_validator("total_amount", "subtotal", "tax_amount", "discount_amount", mode="before")
    @classmethod
    def parse_amounts(cls, value):
        if value in (None, ""):
            return 0.0
        if isinstance(value, (int, float)):
            return float(value)
        if isinstance(value, str):
            normalized = value.strip().replace(",", "")
            match = re.search(r"-?\d+(?:\.\d+)?", normalized)
            if not match:
                raise ValueError("Amount must contain a valid numeric value")
            return float(match.group(0))
        return value

    @field_validator("transaction_type", mode="before")
    @classmethod
    def normalize_transaction_type(cls, value):
        if value is None:
            return "OUT"
        normalized = str(value).strip().upper()
        if normalized in ("OUT", "EXPENSE"):
            return "OUT"
        if normalized in ("IN", "INCOME"):
            return "IN"
        return normalized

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