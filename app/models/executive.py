from sqlalchemy import Column, Integer, String, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from app.database import Base
from datetime import datetime

class Executive(Base):
    __tablename__ = "executives"
    
    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    company_id = Column(Integer, ForeignKey("companies.id"), nullable=False, default=2)
    branch_id = Column(Integer, ForeignKey("branches.id"), nullable=True)
    name = Column(String(255), nullable=False)
    email = Column(String(255), unique=True, nullable=True)
    phone = Column(String(20), nullable=True)
    employee_code = Column(String(50), nullable=True)
    designation = Column(String(100), nullable=True)
    status = Column(String(50), default="ACTIVE")
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    bills = relationship("Bill", back_populates="executive", foreign_keys="Bill.executive_id")
    created_bills = relationship("Bill", back_populates="created_by_executive", foreign_keys="Bill.created_by")
    created_tags = relationship("Tag", back_populates="creator", foreign_keys="Tag.created_by_executive_id")
    wallet_transactions = relationship("WalletTransaction", back_populates="executive")
    
    def __repr__(self):
        return f"<Executive(id={self.id}, name='{self.name}', email='{self.email}')>"