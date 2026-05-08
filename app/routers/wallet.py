from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy.orm import Session
from typing import List, Optional
from uuid import UUID
from datetime import date, datetime
from app.database import get_db
from app.routers.request_context import resolve_company_id, resolve_user_id
from app.schemas.wallet import (
    WalletTransactionCreate,
    WalletTransactionUpdate,
    WalletTransactionResponse,
    WalletSummary,
    WalletFilterParams,
    WalletStats,
    BulkTransactionCreate
)
from app.services.wallet_service import WalletService

router = APIRouter()

@router.post("/transactions", response_model=WalletTransactionResponse, status_code=201)
async def create_transaction(
    request: Request,
    transaction: WalletTransactionCreate,
    db: Session = Depends(get_db)
):
    """
    Create a new wallet transaction (manual entry)
    
    - **transaction_type**: 'IN' for income, 'OUT' for expense
    - **amount**: Transaction amount
    - **executive_id**: Executive ID (optional, for user-specific tracking)
    - **description**: Transaction description
    - **category**: Transaction category
    - **payment_mode**: Payment method (cash, card, bank_transfer, etc.)
    """
    service = WalletService(db)
    company_id = resolve_company_id(request)
    
    # Validate amount
    if transaction.amount <= 0:
        raise HTTPException(status_code=400, detail="Amount must be greater than 0")
    
    # Validate transaction type
    if transaction.transaction_type not in ['IN', 'OUT']:
        raise HTTPException(status_code=400, detail="Transaction type must be 'IN' or 'OUT'")
    
    try:
        new_transaction = service.create_transaction(transaction, company_id=company_id)
        return new_transaction
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to create transaction: {str(e)}")

@router.get("/transactions", response_model=dict)
async def list_transactions(
    request: Request,
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(20, ge=1, le=100, description="Items per page"),
    executive_id: Optional[int] = Query(None, description="Filter by executive"),
    transaction_type: Optional[str] = Query(None, description="Filter by type (IN/OUT)"),
    category: Optional[str] = Query(None, description="Filter by category"),
    payment_mode: Optional[str] = Query(None, description="Filter by payment mode"),
    start_date: Optional[date] = Query(None, description="Start date for filtering"),
    end_date: Optional[date] = Query(None, description="End date for filtering"),
    search: Optional[str] = Query(None, description="Search in description"),
    status: Optional[str] = Query(None, description="Filter by status"),
    min_amount: Optional[float] = Query(None, description="Minimum amount"),
    max_amount: Optional[float] = Query(None, description="Maximum amount"),
    sort_by: Optional[str] = Query("transaction_date", description="Sort field"),
    sort_order: Optional[str] = Query("desc", description="Sort order (asc/desc)"),
    db: Session = Depends(get_db)
):
    """
    List all wallet transactions with comprehensive filters
    
    Supports pagination, filtering by:
    - Executive ID
    - Transaction type (IN/OUT)
    - Category and payment mode
    - Date range
    - Amount range
    - Status
    
    Sort by any field in ascending or descending order
    """
    service = WalletService(db)
    company_id = resolve_company_id(request)
    resolved_user_id = resolve_user_id(request, executive_id)
    
    filters = WalletFilterParams(
        executive_id=resolved_user_id,
        transaction_type=transaction_type,
        category=category,
        payment_mode=payment_mode,
        start_date=start_date,
        end_date=end_date,
        search=search,
        status=status,
        min_amount=min_amount,
        max_amount=max_amount
    )
    
    result = service.list_transactions(
        company_id=company_id,
        page=page,
        page_size=page_size,
        filters=filters,
        sort_by=sort_by,
        sort_order=sort_order
    )
    return {
        "transactions": [
            WalletTransactionResponse.model_validate(t).model_dump()
            for t in result["transactions"]
        ],
        "total": result["total"],
        "page": result["page"],
        "page_size": result["page_size"],
        "total_pages": result["total_pages"],
    }

@router.get("/balance", response_model=dict)
async def get_wallet_balance(
    request: Request,
    executive_id: Optional[int] = Query(None, description="Executive ID for personal balance"),
    branch_id: Optional[int] = Query(None, description="Branch ID for branch balance"),
    as_on_date: Optional[date] = Query(None, description="Balance as on specific date"),
    db: Session = Depends(get_db)
):
    """
    Get current wallet balance
    
    - **executive_id**: Get balance for specific executive
    - **branch_id**: Get balance for specific branch
    - **as_on_date**: Get balance as on specific date
    
    Returns:
    - current_balance: Current wallet balance
    - total_in: Total money received
    - total_out: Total money spent
    - transaction_count: Total number of transactions
    """
    service = WalletService(db)
    company_id = resolve_company_id(request)
    resolved_user_id = resolve_user_id(request, executive_id)
    
    balance = service.get_balance_summary(
        company_id=company_id,
        executive_id=resolved_user_id,
        branch_id=branch_id,
        as_on_date=as_on_date
    )
    
    return balance

@router.get("/summary", response_model=WalletSummary)
async def get_wallet_summary(
    request: Request,
    executive_id: Optional[int] = Query(None, description="Executive ID"),
    period: Optional[str] = Query("all", description="Summary period: today, week, month, year, all"),
    db: Session = Depends(get_db)
):
    """
    Get wallet summary with recent transactions
    
    - **executive_id**: Filter by executive
    - **period**: Time period for summary
    
    Returns comprehensive wallet overview with:
    - Total income and expenses
    - Net balance
    - Recent transactions
    - Period-specific statistics
    """
    service = WalletService(db)
    company_id = resolve_company_id(request)
    resolved_user_id = resolve_user_id(request, executive_id)
    return service.get_wallet_summary(
        company_id=company_id,
        executive_id=resolved_user_id,
        period=period
    )

@router.get("/transactions/{transaction_id}", response_model=WalletTransactionResponse)
async def get_transaction(
    request: Request,
    transaction_id: UUID,
    db: Session = Depends(get_db)
):
    """
    Get specific transaction details by ID
    """
    service = WalletService(db)
    company_id = resolve_company_id(request)
    transaction = service.get_transaction_by_id(transaction_id, company_id=company_id)
    
    if not transaction:
        raise HTTPException(status_code=404, detail="Transaction not found")
    
    return transaction

@router.put("/transactions/{transaction_id}", response_model=WalletTransactionResponse)
async def update_transaction(
    request: Request,
    transaction_id: UUID,
    transaction_update: WalletTransactionUpdate,
    db: Session = Depends(get_db)
):
    """
    Update an existing transaction
    
    Note: Updating amount will recalculate balance_after
    """
    service = WalletService(db)
    company_id = resolve_company_id(request)
    
    # Check if transaction exists
    existing = service.get_transaction_by_id(transaction_id, company_id=company_id)
    if not existing:
        raise HTTPException(status_code=404, detail="Transaction not found")
    
    updated_transaction = service.update_transaction(
        transaction_id, 
        transaction_update, 
        company_id=company_id
    )
    
    return updated_transaction

@router.delete("/transactions/{transaction_id}")
async def delete_transaction(
    request: Request,
    transaction_id: UUID,
    db: Session = Depends(get_db)
):
    """
    Delete a transaction
    
    Note: This will recalculate subsequent balances
    """
    service = WalletService(db)
    company_id = resolve_company_id(request)
    
    success = service.delete_transaction(transaction_id, company_id=company_id)
    if not success:
        raise HTTPException(status_code=404, detail="Transaction not found")
    
    return {"message": "Transaction deleted successfully", "transaction_id": str(transaction_id)}

@router.get("/stats", response_model=WalletStats)
async def get_wallet_statistics(
    request: Request,
    executive_id: Optional[int] = Query(None, description="Executive ID"),
    start_date: Optional[date] = Query(None, description="Start date"),
    end_date: Optional[date] = Query(None, description="End date"),
    db: Session = Depends(get_db)
):
    """
    Get wallet statistics and analytics
    
    Returns:
    - Total transactions count
    - Average transaction amount
    - Largest transaction
    - Category-wise breakdown
    - Payment mode distribution
    - Daily/Monthly trends
    """
    service = WalletService(db)
    company_id = resolve_company_id(request)
    resolved_user_id = resolve_user_id(request, executive_id)
    return service.get_wallet_statistics(
        company_id=company_id,
        executive_id=resolved_user_id,
        start_date=start_date,
        end_date=end_date
    )

@router.get("/categories", response_model=List[dict])
async def get_transaction_categories(
    request: Request,
    db: Session = Depends(get_db)
):
    """
    Get list of transaction categories
    
    Returns predefined and user-created categories
    """
    service = WalletService(db)
    company_id = resolve_company_id(request)
    return service.get_categories(company_id=company_id)

@router.get("/payment-modes", response_model=List[dict])
async def get_payment_modes(
    db: Session = Depends(get_db)
):
    """
    Get list of available payment modes
    """
    return [
        {"id": "cash", "name": "Cash", "icon": "money"},
        {"id": "bank_transfer", "name": "Bank Transfer", "icon": "bank"},
        {"id": "credit_card", "name": "Credit Card", "icon": "credit-card"},
        {"id": "debit_card", "name": "Debit Card", "icon": "credit-card"},
        {"id": "upi", "name": "UPI", "icon": "mobile"},
        {"id": "cheque", "name": "Cheque", "icon": "document"},
        {"id": "other", "name": "Other", "icon": "ellipsis"}
    ]

@router.get("/trends", response_model=dict)
async def get_transaction_trends(
    request: Request,
    executive_id: Optional[int] = Query(None, description="Executive ID"),
    months: int = Query(6, ge=1, le=12, description="Number of months"),
    db: Session = Depends(get_db)
):
    """
    Get transaction trends over time
    
    Returns monthly breakdown of:
    - Total income
    - Total expenses
    - Net balance
    - Transaction count
    """
    service = WalletService(db)
    company_id = resolve_company_id(request)
    resolved_user_id = resolve_user_id(request, executive_id)
    return service.get_transaction_trends(
        company_id=company_id,
        executive_id=resolved_user_id,
        months=months
    )

@router.post("/transactions/bulk", response_model=List[WalletTransactionResponse])
async def bulk_create_transactions(
    request: Request,
    transactions: List[WalletTransactionCreate],
    db: Session = Depends(get_db)
):
    """
    Create multiple transactions at once
    
    Useful for importing transactions or batch processing
    """
    service = WalletService(db)
    company_id = resolve_company_id(request)
    created_transactions = []
    
    for transaction in transactions:
        try:
            new_transaction = service.create_transaction(transaction, company_id=company_id)
            created_transactions.append(new_transaction)
        except Exception as e:
            # Log error but continue with others
            print(f"Error creating transaction: {str(e)}")
    
    return created_transactions

@router.get("/daily-summary", response_model=List[dict])
async def get_daily_summary(
    request: Request,
    start_date: date = Query(..., description="Start date"),
    end_date: date = Query(..., description="End date"),
    executive_id: Optional[int] = Query(None, description="Executive ID"),
    db: Session = Depends(get_db)
):
    """
    Get daily transaction summary
    
    Returns day-wise breakdown of income and expenses
    """
    service = WalletService(db)
    company_id = resolve_company_id(request)
    resolved_user_id = resolve_user_id(request, executive_id)
    return service.get_daily_summary(
        company_id=company_id,
        start_date=start_date,
        end_date=end_date,
        executive_id=resolved_user_id
    )

@router.get("/recent", response_model=List[WalletTransactionResponse])
async def get_recent_transactions(
    request: Request,
    limit: int = Query(10, ge=1, le=50, description="Number of transactions"),
    executive_id: Optional[int] = Query(None, description="Executive ID"),
    transaction_type: Optional[str] = Query(None, description="Filter by type"),
    db: Session = Depends(get_db)
):
    """
    Get most recent transactions
    
    Quick access to latest wallet activity
    """
    service = WalletService(db)
    company_id = resolve_company_id(request)
    resolved_user_id = resolve_user_id(request, executive_id)
    return service.get_recent_transactions(
        company_id=company_id,
        limit=limit,
        executive_id=resolved_user_id,
        transaction_type=transaction_type
    )

@router.post("/reconcile", response_model=dict)
async def reconcile_wallet(
    request: Request,
    executive_id: Optional[int] = Query(None, description="Executive ID"),
    db: Session = Depends(get_db)
):
    """
    Reconcile wallet balance
    
    Recalculates all balances to ensure accuracy
    """
    service = WalletService(db)
    company_id = resolve_company_id(request)
    resolved_user_id = resolve_user_id(request, executive_id)
    result = service.reconcile_balance(company_id=company_id, executive_id=resolved_user_id)
    return result

@router.get("/export")
async def export_transactions(
    request: Request,
    start_date: Optional[date] = Query(None),
    end_date: Optional[date] = Query(None),
    executive_id: Optional[int] = Query(None),
    format: str = Query("json", description="Export format: json, csv"),
    db: Session = Depends(get_db)
):
    """
    Export wallet transactions
    
    Supports JSON and CSV formats
    """
    service = WalletService(db)
    company_id = resolve_company_id(request)
    resolved_user_id = resolve_user_id(request, executive_id)
    transactions = service.get_transactions_for_export(
        company_id=company_id,
        start_date=start_date,
        end_date=end_date,
        executive_id=resolved_user_id
    )
    
    if format == "csv":
        # Convert to CSV format
        import csv
        from io import StringIO
        
        output = StringIO()
        writer = csv.writer(output)
        
        # Write headers
        writer.writerow([
            "Date", "Type", "Amount", "Balance Before", 
            "Balance After", "Category", "Payment Mode", "Description"
        ])
        
        # Write data
        for t in transactions:
            writer.writerow([
                t.transaction_date,
                t.transaction_type,
                t.amount,
                t.balance_before,
                t.balance_after,
                t.category,
                t.payment_mode,
                t.description
            ])
        
        return {"csv_data": output.getvalue()}
    
    return {"transactions": transactions}