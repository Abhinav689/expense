from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.services.dashboard_service import DashboardService

router = APIRouter()


@router.get("/summary", response_model=dict)
async def get_dashboard_summary(
    executive_id: Optional[int] = Query(None, description="Filter by executive ID"),
    branch_id: Optional[int] = Query(None, description="Filter by branch ID"),
    db: Session = Depends(get_db),
):
    service = DashboardService(db)
    return service.get_dashboard_summary(company_id=2, executive_id=executive_id, branch_id=branch_id)


@router.get("/recent-transactions", response_model=list[dict])
async def get_recent_transactions(
    limit: int = Query(10, ge=1, le=50, description="Number of recent transactions"),
    executive_id: Optional[int] = Query(None, description="Filter by executive ID"),
    db: Session = Depends(get_db),
):
    service = DashboardService(db)
    transactions = service.get_recent_transactions(company_id=2, limit=limit, executive_id=executive_id)

    return [
        {
            "id": str(t.id),
            "transaction_type": str(t.transaction_type),
            "amount": float(t.amount),
            "balance_before": float(t.balance_before or 0),
            "balance_after": float(t.balance_after or 0),
            "description": t.description,
            "transaction_date": t.transaction_date.isoformat() if t.transaction_date else None,
            "category": t.category,
            "payment_mode": t.payment_mode,
            "status": t.status,
        }
        for t in transactions
    ]


@router.get("/category-breakdown", response_model=list[dict])
async def get_category_breakdown(
    executive_id: Optional[int] = Query(None, description="Filter by executive ID"),
    start_date: Optional[str] = Query(None, description="Start date (YYYY-MM-DD)"),
    end_date: Optional[str] = Query(None, description="End date (YYYY-MM-DD)"),
    db: Session = Depends(get_db),
):
    service = DashboardService(db)
    categories = service.get_category_breakdown(
        company_id=2,
        executive_id=executive_id,
        start_date=start_date,
        end_date=end_date,
    )

    return [
        {
            "tag_id": row.tag_id,
            "custom_tag": row.custom_tag,
            "total": float(row.total or 0),
            "count": int(row.count or 0),
        }
        for row in categories
    ]
