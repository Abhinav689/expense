from datetime import date, datetime
from typing import Dict, List, Optional
from uuid import UUID

from pydantic import BaseModel, Field


class WalletTransactionCreate(BaseModel):
    transaction_type: str
    amount: float = Field(..., gt=0)
    executive_id: Optional[int] = None
    branch_id: Optional[int] = None
    bill_id: Optional[UUID] = None
    description: Optional[str] = None
    category: Optional[str] = None
    payment_mode: Optional[str] = None
    bank_name: Optional[str] = None
    transaction_reference: Optional[str] = None


class WalletTransactionUpdate(BaseModel):
    amount: Optional[float] = Field(None, gt=0)
    description: Optional[str] = None
    category: Optional[str] = None
    payment_mode: Optional[str] = None
    status: Optional[str] = None


class WalletFilterParams(BaseModel):
    executive_id: Optional[int] = None
    transaction_type: Optional[str] = None
    category: Optional[str] = None
    payment_mode: Optional[str] = None
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    search: Optional[str] = None
    status: Optional[str] = None
    min_amount: Optional[float] = None
    max_amount: Optional[float] = None


class WalletTransactionResponse(BaseModel):
    id: UUID
    company_id: int
    transaction_type: str
    amount: float
    balance_before: float
    balance_after: float
    description: Optional[str]
    transaction_date: datetime
    category: Optional[str]
    payment_mode: Optional[str]
    status: str
    bill_id: Optional[UUID]
    executive_id: Optional[int] = None
    branch_id: Optional[int] = None

    class Config:
        from_attributes = True


class WalletSummary(BaseModel):
    current_balance: float
    total_in: float
    total_out: float
    transaction_count: int
    period: str
    recent_transactions: List[WalletTransactionResponse]
    category_breakdown: Dict[str, Dict[str, float | int]]
    daily_trend: List[Dict[str, float | str]]


class WalletStats(BaseModel):
    total_transactions: int
    average_transaction: float
    largest_transaction: float
    smallest_transaction: float
    most_used_category: str
    most_used_payment_mode: str
    category_distribution: Dict[str, int]
    payment_mode_distribution: Dict[str, int]
    monthly_summary: List[dict]
    income_vs_expense: Dict[str, float]


class BulkTransactionCreate(BaseModel):
    transactions: List[WalletTransactionCreate]