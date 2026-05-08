from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, desc, asc, func, case
from typing import Optional, List, Dict
from uuid import UUID
from datetime import date, datetime, timedelta
import math
from app.models.wallet import WalletTransaction
from app.models.expense import Bill
from app.schemas.wallet import (
    WalletTransactionCreate, 
    WalletTransactionUpdate,
    WalletFilterParams,
    WalletSummary,
    WalletStats
)

class WalletService:
    def __init__(self, db: Session):
        self.db = db
    
    def create_transaction(self, transaction_data: WalletTransactionCreate, company_id: int) -> WalletTransaction:
        """Create a new wallet transaction with automatic balance calculation"""
        
        # Get current balance
        current_balance = self.get_current_balance(
            company_id=company_id,
            executive_id=transaction_data.executive_id,
            branch_id=transaction_data.branch_id
        )
        
        # Calculate new balance
        if transaction_data.transaction_type == 'IN':
            balance_after = current_balance + transaction_data.amount
        else:
            balance_after = current_balance - transaction_data.amount
        
        # Create transaction
        new_transaction = WalletTransaction(
            company_id=company_id,
            branch_id=transaction_data.branch_id,
            executive_id=transaction_data.executive_id,
            transaction_type=transaction_data.transaction_type,
            amount=transaction_data.amount,
            balance_before=current_balance,
            balance_after=balance_after,
            bill_id=transaction_data.bill_id,
            description=transaction_data.description,
            transaction_date=datetime.utcnow(),
            category=transaction_data.category,
            payment_mode=transaction_data.payment_mode,
            bank_name=transaction_data.bank_name,
            transaction_reference=transaction_data.transaction_reference,
            status="COMPLETED"
        )
        
        self.db.add(new_transaction)
        self.db.commit()
        self.db.refresh(new_transaction)
        
        # Recalculate subsequent balances
        self._recalculate_balances_after(
            company_id=company_id,
            executive_id=transaction_data.executive_id,
            after_timestamp=new_transaction.transaction_date
        )
        
        return new_transaction

    def create_transaction_from_bill(self, bill: Bill) -> WalletTransaction:
        """Create wallet transaction derived from a bill entry."""
        existing = self.db.query(WalletTransaction).filter(
            WalletTransaction.bill_id == bill.id,
            WalletTransaction.company_id == bill.company_id,
        ).first()
        if existing:
            return existing

        current_balance = self.get_current_balance(
            company_id=bill.company_id,
            executive_id=bill.executive_id,
            branch_id=bill.branch_id,
        )

        is_income = str(bill.transaction_type) in ("IN", "TransactionType.IN")
        if is_income:
            balance_after = current_balance + bill.total_amount
        else:
            balance_after = current_balance - bill.total_amount

        transaction = WalletTransaction(
            company_id=bill.company_id,
            branch_id=bill.branch_id,
            executive_id=bill.executive_id,
            transaction_type=bill.transaction_type,
            amount=bill.total_amount,
            balance_before=current_balance,
            balance_after=balance_after,
            bill_id=bill.id,
            description=f"Bill: {bill.bill_name}",
            transaction_date=datetime.utcnow(),
            category=bill.custom_tag or (bill.tag.name if getattr(bill, "tag", None) else None),
            status="COMPLETED",
        )

        self.db.add(transaction)
        self.db.commit()
        self.db.refresh(transaction)
        return transaction
    
    def get_current_balance(
        self, 
        company_id: int, 
        executive_id: Optional[int] = None,
        branch_id: Optional[int] = None,
        as_on_date: Optional[date] = None
    ) -> float:
        """Calculate current wallet balance"""
        
        query = self.db.query(
            func.coalesce(func.sum(
                case(
                    (WalletTransaction.transaction_type == 'IN', WalletTransaction.amount),
                    else_=-WalletTransaction.amount
                )
            ), 0)
        ).filter(WalletTransaction.company_id == company_id)
        
        if executive_id:
            query = query.filter(WalletTransaction.executive_id == executive_id)
        
        if branch_id:
            query = query.filter(WalletTransaction.branch_id == branch_id)
        
        if as_on_date:
            query = query.filter(
                func.date(WalletTransaction.transaction_date) <= as_on_date
            )
        
        return float(query.scalar())
    
    def get_balance_summary(
        self,
        company_id: int,
        executive_id: Optional[int] = None,
        branch_id: Optional[int] = None,
        as_on_date: Optional[date] = None
    ) -> dict:
        """Get comprehensive balance summary"""
        
        query = self.db.query(WalletTransaction).filter(
            WalletTransaction.company_id == company_id
        )
        
        if executive_id:
            query = query.filter(WalletTransaction.executive_id == executive_id)
        
        if branch_id:
            query = query.filter(WalletTransaction.branch_id == branch_id)
        
        if as_on_date:
            query = query.filter(
                func.date(WalletTransaction.transaction_date) <= as_on_date
            )
        
        total_in = float(query.filter(
            WalletTransaction.transaction_type == 'IN'
        ).with_entities(
            func.coalesce(func.sum(WalletTransaction.amount), 0)
        ).scalar())
        
        total_out = float(query.filter(
            WalletTransaction.transaction_type == 'OUT'
        ).with_entities(
            func.coalesce(func.sum(WalletTransaction.amount), 0)
        ).scalar())
        
        transaction_count = query.count()
        
        return {
            "current_balance": total_in - total_out,
            "total_in": total_in,
            "total_out": total_out,
            "transaction_count": transaction_count,
            "last_updated": datetime.utcnow()
        }
    
    def get_wallet_summary(
        self,
        company_id: int,
        executive_id: Optional[int] = None,
        period: str = "all"
    ) -> WalletSummary:
        """Get wallet summary with recent transactions and breakdown"""
        
        # Calculate date range based on period
        end_date = datetime.utcnow()
        if period == "today":
            start_date = end_date.replace(hour=0, minute=0, second=0)
        elif period == "week":
            start_date = end_date - timedelta(days=7)
        elif period == "month":
            start_date = end_date - timedelta(days=30)
        elif period == "year":
            start_date = end_date - timedelta(days=365)
        else:
            start_date = datetime(2000, 1, 1)  # All time
        
        # Get balance summary
        balance = self.get_balance_summary(company_id, executive_id)
        
        # Get recent transactions
        recent_transactions = self.get_recent_transactions(
            company_id=company_id,
            limit=10,
            executive_id=executive_id
        )
        
        # Get category breakdown
        category_query = self.db.query(
            WalletTransaction.category,
            func.coalesce(func.sum(WalletTransaction.amount), 0).label('total'),
            func.count(WalletTransaction.id).label('count')
        ).filter(
            WalletTransaction.company_id == company_id,
            WalletTransaction.transaction_date >= start_date
        )
        
        if executive_id:
            category_query = category_query.filter(
                WalletTransaction.executive_id == executive_id
            )
        
        categories = category_query.group_by(WalletTransaction.category).all()
        
        category_breakdown = {
            cat[0] or "Uncategorized": {
                "total": float(cat[1]),
                "count": cat[2]
            }
            for cat in categories
        }
        
        # Get daily trend
        daily_query = self.db.query(
            func.date(WalletTransaction.transaction_date).label('date'),
            WalletTransaction.transaction_type,
            func.sum(WalletTransaction.amount).label('total')
        ).filter(
            WalletTransaction.company_id == company_id,
            WalletTransaction.transaction_date >= start_date
        )
        
        if executive_id:
            daily_query = daily_query.filter(
                WalletTransaction.executive_id == executive_id
            )
        
        daily_data = daily_query.group_by(
            func.date(WalletTransaction.transaction_date),
            WalletTransaction.transaction_type
        ).order_by('date').all()
        
        # Format daily trend
        daily_trend = []
        date_map = {}
        for item in daily_data:
            date_str = str(item[0])
            if date_str not in date_map:
                date_map[date_str] = {"date": date_str, "income": 0, "expense": 0}
            if item[1] == 'IN':
                date_map[date_str]["income"] = float(item[2])
            else:
                date_map[date_str]["expense"] = float(item[2])
        
        daily_trend = list(date_map.values())
        
        return WalletSummary(
            current_balance=balance["current_balance"],
            total_in=balance["total_in"],
            total_out=balance["total_out"],
            transaction_count=balance["transaction_count"],
            period=period,
            recent_transactions=recent_transactions,
            category_breakdown=category_breakdown,
            daily_trend=daily_trend
        )
    
    def get_wallet_statistics(
        self,
        company_id: int,
        executive_id: Optional[int] = None,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None
    ) -> WalletStats:
        """Get comprehensive wallet statistics"""
        
        query = self.db.query(WalletTransaction).filter(
            WalletTransaction.company_id == company_id
        )
        
        if executive_id:
            query = query.filter(WalletTransaction.executive_id == executive_id)
        
        if start_date:
            query = query.filter(func.date(WalletTransaction.transaction_date) >= start_date)
        
        if end_date:
            query = query.filter(func.date(WalletTransaction.transaction_date) <= end_date)
        
        # Basic stats
        total_transactions = query.count()
        
        avg_amount = float(query.with_entities(
            func.avg(WalletTransaction.amount)
        ).scalar() or 0)
        
        largest = query.order_by(desc(WalletTransaction.amount)).first()
        smallest = query.order_by(asc(WalletTransaction.amount)).first()
        
        # Most used category
        category_stats = query.with_entities(
            WalletTransaction.category,
            func.count(WalletTransaction.id).label('count')
        ).group_by(WalletTransaction.category).order_by(desc('count')).first()
        
        # Payment mode distribution
        payment_stats = query.with_entities(
            WalletTransaction.payment_mode,
            func.count(WalletTransaction.id).label('count')
        ).filter(WalletTransaction.payment_mode.isnot(None)).group_by(
            WalletTransaction.payment_mode
        ).all()
        
        # Monthly summary
        monthly_data = query.with_entities(
            func.date_trunc('month', WalletTransaction.transaction_date).label('month'),
            func.sum(WalletTransaction.amount).label('total'),
            WalletTransaction.transaction_type
        ).group_by('month', WalletTransaction.transaction_type).order_by('month').all()
        
        return WalletStats(
            total_transactions=total_transactions,
            average_transaction=round(avg_amount, 2),
            largest_transaction=float(largest.amount) if largest else 0,
            smallest_transaction=float(smallest.amount) if smallest else 0,
            most_used_category=(category_stats[0] or "Uncategorized") if category_stats else "N/A",
            most_used_payment_mode=payment_stats[0][0] if payment_stats else "N/A",
            category_distribution={},
            payment_mode_distribution={p[0]: p[1] for p in payment_stats},
            monthly_summary=[],
            income_vs_expense={}
        )
    
    def list_transactions(
        self,
        company_id: int,
        page: int = 1,
        page_size: int = 20,
        filters: WalletFilterParams = None,
        sort_by: str = "transaction_date",
        sort_order: str = "desc"
    ) -> dict:
        """List transactions with filters and pagination"""
        
        query = self.db.query(WalletTransaction).filter(
            WalletTransaction.company_id == company_id
        )
        
        # Apply filters
        if filters:
            if filters.executive_id:
                query = query.filter(WalletTransaction.executive_id == filters.executive_id)
            
            if filters.transaction_type:
                query = query.filter(WalletTransaction.transaction_type == filters.transaction_type)
            
            if filters.category:
                query = query.filter(WalletTransaction.category.ilike(f"%{filters.category}%"))
            
            if filters.payment_mode:
                query = query.filter(WalletTransaction.payment_mode == filters.payment_mode)
            
            if filters.start_date:
                query = query.filter(func.date(WalletTransaction.transaction_date) >= filters.start_date)
            
            if filters.end_date:
                query = query.filter(func.date(WalletTransaction.transaction_date) <= filters.end_date)
            
            if filters.search:
                query = query.filter(
                    or_(
                        WalletTransaction.description.ilike(f"%{filters.search}%"),
                        WalletTransaction.category.ilike(f"%{filters.search}%"),
                        WalletTransaction.transaction_reference.ilike(f"%{filters.search}%")
                    )
                )
            
            if filters.status:
                query = query.filter(WalletTransaction.status == filters.status)
            
            if filters.min_amount:
                query = query.filter(WalletTransaction.amount >= filters.min_amount)
            
            if filters.max_amount:
                query = query.filter(WalletTransaction.amount <= filters.max_amount)
        
        # Get total count
        total = query.count()
        total_pages = math.ceil(total / page_size) if total > 0 else 0
        
        # Apply sorting
        sort_column = getattr(WalletTransaction, sort_by, WalletTransaction.transaction_date)
        if sort_order == "asc":
            query = query.order_by(asc(sort_column))
        else:
            query = query.order_by(desc(sort_column))
        
        # Paginate
        transactions = query.offset((page - 1) * page_size).limit(page_size).all()
        
        return {
            "transactions": transactions,
            "total": total,
            "page": page,
            "page_size": page_size,
            "total_pages": total_pages
        }
    
    def get_transaction_by_id(self, transaction_id: UUID, company_id: int) -> Optional[WalletTransaction]:
        """Get transaction by ID"""
        return self.db.query(WalletTransaction).filter(
            WalletTransaction.id == transaction_id,
            WalletTransaction.company_id == company_id
        ).first()
    
    def update_transaction(
        self, 
        transaction_id: UUID, 
        update_data: WalletTransactionUpdate, 
        company_id: int
    ) -> Optional[WalletTransaction]:
        """Update transaction and recalculate balances"""
        
        transaction = self.get_transaction_by_id(transaction_id, company_id)
        if not transaction:
            return None
        
        # Update fields
        if update_data.amount is not None:
            transaction.amount = update_data.amount
            # Recalculate balance_after
            if transaction.transaction_type == 'IN':
                transaction.balance_after = transaction.balance_before + update_data.amount
            else:
                transaction.balance_after = transaction.balance_before - update_data.amount
        
        if update_data.description is not None:
            transaction.description = update_data.description
        
        if update_data.category is not None:
            transaction.category = update_data.category
        
        if update_data.payment_mode is not None:
            transaction.payment_mode = update_data.payment_mode
        
        if update_data.status is not None:
            transaction.status = update_data.status
        
        self.db.commit()
        self.db.refresh(transaction)
        
        # Recalculate subsequent balances
        self._recalculate_balances_after(
            company_id=company_id,
            executive_id=transaction.executive_id,
            after_timestamp=transaction.transaction_date
        )
        
        return transaction
    
    def delete_transaction(self, transaction_id: UUID, company_id: int) -> bool:
        """Delete transaction and recalculate balances"""
        
        transaction = self.get_transaction_by_id(transaction_id, company_id)
        if not transaction:
            return False
        
        executive_id = transaction.executive_id
        timestamp = transaction.transaction_date
        
        self.db.delete(transaction)
        self.db.commit()
        
        # Recalculate subsequent balances
        self._recalculate_balances_after(
            company_id=company_id,
            executive_id=executive_id,
            after_timestamp=timestamp
        )
        
        return True
    
    def get_recent_transactions(
        self,
        company_id: int,
        limit: int = 10,
        executive_id: Optional[int] = None,
        transaction_type: Optional[str] = None
    ) -> List[WalletTransaction]:
        """Get recent transactions"""
        
        query = self.db.query(WalletTransaction).filter(
            WalletTransaction.company_id == company_id
        )
        
        if executive_id:
            query = query.filter(WalletTransaction.executive_id == executive_id)
        
        if transaction_type:
            query = query.filter(WalletTransaction.transaction_type == transaction_type)
        
        return query.order_by(desc(WalletTransaction.transaction_date)).limit(limit).all()
    
    def get_transaction_trends(
        self,
        company_id: int,
        executive_id: Optional[int] = None,
        months: int = 6
    ) -> dict:
        """Get transaction trends over months"""
        
        start_date = datetime.utcnow() - timedelta(days=30 * months)
        
        query = self.db.query(
            func.date_trunc('month', WalletTransaction.transaction_date).label('month'),
            WalletTransaction.transaction_type,
            func.sum(WalletTransaction.amount).label('total'),
            func.count(WalletTransaction.id).label('count')
        ).filter(
            WalletTransaction.company_id == company_id,
            WalletTransaction.transaction_date >= start_date
        )
        
        if executive_id:
            query = query.filter(WalletTransaction.executive_id == executive_id)
        
        results = query.group_by('month', WalletTransaction.transaction_type).order_by('month').all()
        
        # Format results
        trends = {}
        for result in results:
            month_key = str(result.month)
            if month_key not in trends:
                trends[month_key] = {
                    "month": month_key,
                    "income": 0,
                    "expenses": 0,
                    "transaction_count": 0
                }
            
            if result.transaction_type == 'IN':
                trends[month_key]["income"] = float(result.total)
            else:
                trends[month_key]["expenses"] = float(result.total)
            
            trends[month_key]["transaction_count"] += result.count
        
        return {
            "trends": list(trends.values()),
            "months": months,
            "start_date": start_date.isoformat(),
            "end_date": datetime.utcnow().isoformat()
        }
    
    def _recalculate_balances_after(
        self,
        company_id: int,
        executive_id: Optional[int] = None,
        after_timestamp: datetime = None
    ):
        """Recalculate balances for transactions after a given timestamp"""
        
        if not after_timestamp:
            return
        
        # Get all transactions after the timestamp
        query = self.db.query(WalletTransaction).filter(
            WalletTransaction.company_id == company_id,
            WalletTransaction.transaction_date > after_timestamp
        )
        
        if executive_id:
            query = query.filter(WalletTransaction.executive_id == executive_id)
        
        subsequent_transactions = query.order_by(
            asc(WalletTransaction.transaction_date)
        ).all()
        
        # Recalculate balances sequentially
        for transaction in subsequent_transactions:
            # Get previous transaction's balance
            prev_transaction = self.db.query(WalletTransaction).filter(
                WalletTransaction.company_id == company_id,
                WalletTransaction.transaction_date < transaction.transaction_date
            )
            
            if executive_id:
                prev_transaction = prev_transaction.filter(
                    WalletTransaction.executive_id == executive_id                )
            
            prev_transaction = prev_transaction.order_by(
                desc(WalletTransaction.transaction_date)
            ).first()
            
            balance_before = prev_transaction.balance_after if prev_transaction else 0
            
            if transaction.transaction_type == 'IN':
                balance_after = balance_before + transaction.amount
            else:
                balance_after = balance_before - transaction.amount
            
            transaction.balance_before = balance_before
            transaction.balance_after = balance_after
        
        self.db.commit()
    
    def get_categories(self, company_id: int) -> List[dict]:
        """Get unique categories from transactions"""
        
        categories = self.db.query(
            WalletTransaction.category,
            func.count(WalletTransaction.id).label('count')
        ).filter(
            WalletTransaction.company_id == company_id,
            WalletTransaction.category.isnot(None)
        ).group_by(WalletTransaction.category).order_by(desc('count')).all()
        
        return [
            {
                "name": cat[0],
                "transaction_count": cat[1]
            }
            for cat in categories
        ]
    
    def get_daily_summary(
        self,
        company_id: int,
        start_date: date,
        end_date: date,
        executive_id: Optional[int] = None
    ) -> List[dict]:
        """Get daily transaction summary"""
        
        query = self.db.query(
            func.date(WalletTransaction.transaction_date).label('date'),
            func.sum(
                case((WalletTransaction.transaction_type == 'IN', WalletTransaction.amount), else_=0)
            ).label('income'),
            func.sum(
                case((WalletTransaction.transaction_type == 'OUT', WalletTransaction.amount), else_=0)
            ).label('expense'),
            func.count(WalletTransaction.id).label('count')
        ).filter(
            WalletTransaction.company_id == company_id,
            func.date(WalletTransaction.transaction_date) >= start_date,
            func.date(WalletTransaction.transaction_date) <= end_date
        )
        
        if executive_id:
            query = query.filter(WalletTransaction.executive_id == executive_id)
        
        results = query.group_by(func.date(WalletTransaction.transaction_date)).order_by('date').all()
        
        return [
            {
                "date": str(r[0]),
                "income": float(r[1] or 0),
                "expense": float(r[2] or 0),
                "net": float(r[1] or 0) - float(r[2] or 0),
                "transaction_count": r[3]
            }
            for r in results
        ]
    
    def reconcile_balance(self, company_id: int, executive_id: Optional[int] = None) -> dict:
        """Full balance reconciliation"""
        
        # Get all transactions in order
        query = self.db.query(WalletTransaction).filter(
            WalletTransaction.company_id == company_id
        )
        
        if executive_id:
            query = query.filter(WalletTransaction.executive_id == executive_id)
        
        transactions = query.order_by(asc(WalletTransaction.transaction_date)).all()
        
        # Recalculate all balances
        running_balance = 0
        updated_count = 0
        
        for transaction in transactions:
            transaction.balance_before = running_balance
            
            if transaction.transaction_type == 'IN':
                running_balance += transaction.amount
            else:
                running_balance -= transaction.amount
            
            transaction.balance_after = running_balance
            updated_count += 1
        
        self.db.commit()
        
        return {
            "message": "Balance reconciliation completed",
            "transactions_updated": updated_count,
            "final_balance": running_balance
        }
    
    def get_transactions_for_export(
        self,
        company_id: int,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None,
        executive_id: Optional[int] = None
    ) -> List[WalletTransaction]:
        """Get transactions for export"""
        
        query = self.db.query(WalletTransaction).filter(
            WalletTransaction.company_id == company_id
        )
        
        if executive_id:
            query = query.filter(WalletTransaction.executive_id == executive_id)
        
        if start_date:
            query = query.filter(func.date(WalletTransaction.transaction_date) >= start_date)
        
        if end_date:
            query = query.filter(func.date(WalletTransaction.transaction_date) <= end_date)
        
        return query.order_by(desc(WalletTransaction.transaction_date)).all()