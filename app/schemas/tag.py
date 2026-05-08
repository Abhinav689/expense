from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime

class TagCreate(BaseModel):
    name: str = Field(..., max_length=255)
    description: Optional[str] = None
    source: str = "USER_CREATED"
    created_by_executive_id: Optional[int] = None
    loggedin_user_id: Optional[int] = None
    loggedin_user_type: Optional[int] = None

class TagUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    is_active: Optional[bool] = None

class TagResponse(BaseModel):
    id: int
    company_id: int
    name: str
    description: Optional[str]
    source: str
    is_active: bool
    created_at: datetime
    updated_at: Optional[datetime]
    
    class Config:
        from_attributes = True