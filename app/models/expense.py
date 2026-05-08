from sqlalchemy import Column, Integer, String, Float, Date, DateTime, Boolean, Enum as SQLEnum, ForeignKey, Text
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship
from app.database import Base
import uuid
from datetime import datetime
import enum

class TransactionType(str, enum.Enum):
    IN = "IN"
    OUT = "OUT"

class BillStatus(str, enum.Enum):
    PENDING = "PENDING"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"

class FileType(str, enum.Enum):
    JPG = "JPG"
    PNG = "PNG"
    PDF = "PDF"

class Bill(Base):
    __tablename__ = "bills"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    company_id = Column(Integer, ForeignKey("companies.id"), nullable=False, default=2)
    branch_id = Column(Integer, ForeignKey("branches.id"), nullable=True)
    executive_id = Column(Integer, ForeignKey("executives.id"), nullable=False)
    
    # Bill Details
    bill_name = Column(String(500), nullable=False)
    bill_number = Column(String(100), nullable=True)
    total_amount = Column(Float, nullable=False, default=0.00)
    subtotal = Column(Float, default=0.00)
    tax_amount = Column(Float, default=0.00)
    discount_amount = Column(Float, default=0.00)
    bill_date = Column(Date, nullable=False)
    due_date = Column(Date, nullable=True)
    
    # Transaction Type
    transaction_type = Column(SQLEnum(TransactionType), default=TransactionType.OUT, nullable=False)
    
    # Category/Tag
    tag_id = Column(Integer, ForeignKey("tags.id"), nullable=True)
    custom_tag = Column(String(255), nullable=True)
    
    # Status
    status = Column(SQLEnum(BillStatus), default=BillStatus.PENDING)
    
    # Notes
    description = Column(Text, nullable=True)
    remarks = Column(Text, nullable=True)
    
    # Vendor/Supplier Info
    vendor_name = Column(String(255), nullable=True)
    vendor_gst = Column(String(50), nullable=True)
    vendor_phone = Column(String(20), nullable=True)
    vendor_email = Column(String(255), nullable=True)
    
    # OCR Metadata
    is_scanned = Column(Boolean, default=False)
    ocr_confidence = Column(Float, nullable=True)
    ocr_raw_data = Column(JSONB, nullable=True)
    
    # System Fields
    created_by = Column(Integer, ForeignKey("executives.id"), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    deleted_at = Column(DateTime, nullable=True)
    
    # Relationships
    tag = relationship("Tag", back_populates="bills", foreign_keys=[tag_id])
    executive = relationship("Executive", back_populates="bills", foreign_keys=[executive_id])
    created_by_executive = relationship("Executive", back_populates="created_bills", foreign_keys=[created_by])
    attachments = relationship("BillAttachment", back_populates="bill", cascade="all, delete-orphan")
    wallet_transactions = relationship("WalletTransaction", back_populates="bill")
    
    def __repr__(self):
        return f"<Bill(id={self.id}, name='{self.bill_name}', amount={self.total_amount})>"

class BillAttachment(Base):
    __tablename__ = "bill_attachments"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    bill_id = Column(UUID(as_uuid=True), ForeignKey("bills.id", ondelete="CASCADE"), nullable=False)
    file_name = Column(String(500), nullable=False)
    file_path = Column(Text, nullable=False)
    file_type = Column(SQLEnum(FileType), nullable=False)
    file_size = Column(Integer, nullable=True)
    mime_type = Column(String(100), nullable=True)
    is_original = Column(Boolean, default=False)
    ocr_processed = Column(Boolean, default=False)
    ocr_data = Column(JSONB, nullable=True)
    uploaded_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    bill = relationship("Bill", back_populates="attachments")
    
    def __repr__(self):
        return f"<BillAttachment(id={self.id}, file='{self.file_name}', type={self.file_type})>"