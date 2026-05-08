from pydantic import BaseModel, Field, EmailStr, validator
from typing import Optional, List
from datetime import datetime

class ExecutiveCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=255, description="Executive's full name")
    email: Optional[str] = Field(None, description="Email address")
    phone: Optional[str] = Field(None, max_length=20, description="Phone number")
    employee_code: Optional[str] = Field(None, max_length=50, description="Employee code")
    designation: Optional[str] = Field(None, max_length=100, description="Job designation")

    @validator('phone')
    def validate_phone(cls, v):
        if v and len(v) < 10:
            raise ValueError('Phone number must be at least 10 digits')
        return v

class ExecutiveUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=2, max_length=255)
    email: Optional[str] = None
    phone: Optional[str] = Field(None, max_length=20)
    employee_code: Optional[str] = Field(None, max_length=50)
    designation: Optional[str] = Field(None, max_length=100)
    status: Optional[str] = None

class ExecutiveResponse(BaseModel):
    id: int
    company_id: int
    name: str
    email: Optional[str]
    phone: Optional[str]
    employee_code: Optional[str]
    designation: Optional[str]
    status: str
    created_at: datetime
    updated_at: Optional[datetime]
    
    class Config:
        from_attributes = True

class ExecutiveSuggestion(BaseModel):
    id: int
    name: str
    email: Optional[str]
    employee_code: Optional[str]
    
    class Config:
        from_attributes = True

class ExecutiveListResponse(BaseModel):
    executives: List[ExecutiveResponse]
    total: int
    page: int
    page_size: int
    total_pages: int

class ExecutiveStats(BaseModel):
    executive_id: int
    executive_name: str
    total_bills: int
    total_expenses: float
    total_income: float
    average_bill_amount: float
    categories_used: int
    this_month_expenses: float
    last_month_expenses: float