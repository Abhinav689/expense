from sqlalchemy import Column, Integer, String, Boolean, DateTime, Enum as SQLEnum, ForeignKey, Text
from sqlalchemy.orm import relationship
from app.database import Base
from datetime import datetime
import enum

class TagSource(str, enum.Enum):
    PREDEFINED = "PREDEFINED"
    USER_CREATED = "USER_CREATED"
    OCR_GENERATED = "OCR_GENERATED"

class Tag(Base):
    __tablename__ = "tags"
    
    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    company_id = Column(Integer, ForeignKey("companies.id"), nullable=False, default=2)
    name = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    source = Column(SQLEnum(TagSource), default=TagSource.PREDEFINED)
    created_by_executive_id = Column(Integer, ForeignKey("executives.id"), nullable=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    bills = relationship("Bill", back_populates="tag", foreign_keys="Bill.tag_id")
    creator = relationship("Executive", back_populates="created_tags", foreign_keys=[created_by_executive_id])
    
    # Unique constraint
    __table_args__ = (
        # Unique constraint on company_id and name
        # This will be created via the SQL migration
    )
    
    def __repr__(self):
        return f"<Tag(id={self.id}, name='{self.name}', source={self.source})>"