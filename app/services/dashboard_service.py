from sqlalchemy.orm import Session
from sqlalchemy import func, extract, case
from typing import Optional
from datetime import datetime, timedelta
from app.models.expense import Bill
from app.models.wallet import WalletTransaction

class DashboardService:
    def __init__(self, db: Session):
        self.db = db
    
    def get_dashboard_summary(
        self,
        company_id: int,
        executive_id: Optional[int] = None,
        branch_id: Optional[int] = None
    ):
        """Get dashboard summary"""
        query = self.db.query(
            func.coalesce(func.sum(
                case((Bill.transaction_type == 'IN', Bill.total_amount), else_=0)
            ), 0).label('total_in'),
            func.coalesce(func.sum(
                case((Bill.transaction_type == 'OUT', Bill.total_amount), else_=0)
            ), 0).label('total_out'),
            func.count(Bill.id).label('total_bills')
        ).filter(
            Bill.company_id == company_id,
            Bill.deleted_at.is_(None)
        )
        
        if executive_id:
            query = query.filter(Bill.executive_id == executive_id)
        if branch_id:
            query = query.filter(Bill.branch_id == branch_id)
        
        result = query.first()
        
        total_in = float(result.total_in) if result.total_in else 0
        total_out = float(result.total_out) if result.total_out else 0
        
        return {
            "total_in": total_in,
            "total_out": total_out,
            "wallet_balance": total_in - total_out,
            "total_bills": result.total_bills
        }
    
    def get_recent_transactions(
        self,
        company_id: int,
        limit: int = 10,
        executive_id: Optional[int] = None
    ):
        """Get recent transactions"""
        query = self.db.query(WalletTransaction).filter(
            WalletTransaction.company_id == company_id
        )
        
        if executive_id:
            query = query.filter(WalletTransaction.executive_id == executive_id)
        
        return query.order_by(WalletTransaction.transaction_date.desc()).limit(limit).all()
    
    def get_category_breakdown(
        self,
        company_id: int,
        executive_id: Optional[int] = None,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None
    ):
        """Get expense breakdown by category"""
        query = self.db.query(
            Bill.tag_id,
            Bill.custom_tag,
            func.sum(Bill.total_amount).label('total'),
            func.count(Bill.id).label('count')
        ).filter(
            Bill.company_id == company_id,
            Bill.transaction_type == 'OUT',
            Bill.deleted_at.is_(None)
        )
        
        if executive_id:
            query = query.filter(Bill.executive_id == executive_id)
        if start_date:
            query = query.filter(Bill.bill_date >= start_date)
        if end_date:
            query = query.filter(Bill.bill_date <= end_date)
        
        return query.group_by(Bill.tag_id, Bill.custom_tag).all()
    
    def get_monthly_trend(
        self,
        company_id: int,
        months: int = 6,
        executive_id: Optional[int] = None
    ):
        """Get monthly income/expense trend"""
        start_date = datetime.now() - timedelta(days=30 * months)
        
        query = self.db.query(
            extract('year', Bill.bill_date).label('year'),
            extract('month', Bill.bill_date).label('month'),
            Bill.transaction_type,
            func.sum(Bill.total_amount).label('total')
        ).filter(
            Bill.company_id == company_id,
            Bill.bill_date >= start_date.date(),
            Bill.deleted_at.is_(None)
        )
        
        if executive_id:
            query = query.filter(Bill.executive_id == executive_id)
        
        return query.group_by('year', 'month', Bill.transaction_type).order_by('year', 'month').all()