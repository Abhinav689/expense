from sqlalchemy import Column, Integer, String, Float, DateTime, Enum as SQLEnum, ForeignKey, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from app.database import Base
import uuid
from datetime import datetime
from app.models.expense import TransactionType

class WalletTransaction(Base):
    __tablename__ = "wallet_transactions"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    company_id = Column(Integer, ForeignKey("companies.id"), nullable=False, default=2)
    branch_id = Column(Integer, ForeignKey("branches.id"), nullable=True)
    executive_id = Column(Integer, ForeignKey("executives.id"), nullable=True)
    
    transaction_type = Column(SQLEnum(TransactionType), nullable=False)
    amount = Column(Float, nullable=False)
    balance_before = Column(Float, default=0.00)
    balance_after = Column(Float, default=0.00)
    
    # Reference
    bill_id = Column(UUID(as_uuid=True), ForeignKey("bills.id"), nullable=True)
    reference_number = Column(String(100), nullable=True)
    description = Column(Text, nullable=True)
    
    # Transaction Date
    transaction_date = Column(DateTime, default=datetime.utcnow)
    
    # Category
    category = Column(String(100), nullable=True)
    
    # Payment Details
    payment_mode = Column(String(50), nullable=True)
    bank_name = Column(String(255), nullable=True)
    transaction_reference = Column(String(255), nullable=True)
    
    # Status
    status = Column(String(50), default="COMPLETED")
    
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    bill = relationship("Bill", back_populates="wallet_transactions")
    executive = relationship("Executive", back_populates="wallet_transactions")
    
    def __repr__(self):
        return f"<WalletTransaction(id={self.id}, type={self.transaction_type}, amount={self.amount})>"