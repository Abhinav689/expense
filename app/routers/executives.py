from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy.orm import Session
from typing import List, Optional
from app.database import get_db
from app.schemas.executive import (
    ExecutiveCreate, 
    ExecutiveUpdate, 
    ExecutiveResponse,
    ExecutiveListResponse
)
from app.services.executive_service import ExecutiveService
from app.routers.request_context import resolve_company_id, resolve_user_id, resolve_user_type

router = APIRouter()

@router.post("/", response_model=ExecutiveResponse, status_code=201)
async def create_executive(
    request: Request,
    executive: ExecutiveCreate,
    db: Session = Depends(get_db)
):
    """
    Create a new executive/user for expense tracking
    
    - **name**: Executive's full name
    - **email**: Unique email address
    - **phone**: Contact number
    - **employee_code**: Employee identification code
    - **designation**: Job title/designation
    - **branch_id**: Branch assignment (optional)
    """
    service = ExecutiveService(db)
    company_id = resolve_company_id(request)
    
    # Check if executive with same email exists
    existing = service.get_executive_by_email(executive.email, company_id=company_id)
    if existing:
        raise HTTPException(
            status_code=400, 
            detail="Executive with this email already exists"
        )
    
    new_executive = service.create_executive(executive, company_id=company_id)
    return new_executive

@router.get("/", response_model=ExecutiveListResponse)
async def list_executives(
    request: Request,
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(20, ge=1, le=100, description="Items per page"),
    search: Optional[str] = Query(None, description="Search by name, email, or phone"),
    status: Optional[str] = Query(None, description="Filter by status (ACTIVE/INACTIVE)"),
    use_bizwy: bool = Query(True, description="Fetch executives from Bizwy API"),
    loggedin_user_id: Optional[int] = Query(
        None,
        description="Bizwy logged-in user id (optional, dynamic per request)",
    ),
    loggedin_user_type: Optional[int] = Query(
        None,
        description="Bizwy logged-in user type (optional, dynamic per request)",
    ),
    db: Session = Depends(get_db)
):
    """
    List all executives with pagination and filters
    
    - **page**: Page number (starts from 1)
    - **page_size**: Number of items per page
    - **search**: Search term for name, email, or phone
    - **status**: Filter by executive status
    - **use_bizwy**: If true, pull from Bizwy with local fallback
    """
    service = ExecutiveService(db)
    company_id = resolve_company_id(request)
    resolved_user_id = resolve_user_id(request, loggedin_user_id)
    resolved_user_type = resolve_user_type(request, loggedin_user_type)
    if use_bizwy:
        return service.list_executives_from_bizwy(
            company_id=company_id,
            page=page,
            page_size=page_size,
            search=search,
            status=status,
            loggedin_user_id=resolved_user_id,
            loggedin_user_type=resolved_user_type,
        )
    return service.list_executives(
        company_id=company_id,
        page=page,
        page_size=page_size,
        search=search,
        status=status,
    )

@router.get("/me", response_model=ExecutiveResponse)
async def get_current_executive(
    request: Request,
    executive_id: int = Query(..., description="Executive ID"),
    db: Session = Depends(get_db)
):
    """
    Get current executive details by ID
    This endpoint is used to get the logged-in user's details
    """
    service = ExecutiveService(db)
    company_id = resolve_company_id(request)
    resolved_user_id = resolve_user_id(request, executive_id)
    executive = service.get_executive_by_id(resolved_user_id, company_id=company_id)
    if not executive:
        raise HTTPException(status_code=404, detail="Executive not found")
    return executive

@router.get("/{executive_id}", response_model=ExecutiveResponse)
async def get_executive(
    request: Request,
    executive_id: int,
    db: Session = Depends(get_db)
):
    """
    Get executive details by ID
    
    - **executive_id**: Executive's unique identifier
    """
    service = ExecutiveService(db)
    company_id = resolve_company_id(request)
    executive = service.get_executive_by_id(executive_id, company_id=company_id)
    if not executive:
        raise HTTPException(status_code=404, detail="Executive not found")
    return executive

@router.get("/code/{employee_code}", response_model=ExecutiveResponse)
async def get_executive_by_code(
    request: Request,
    employee_code: str,
    db: Session = Depends(get_db)
):
    """
    Get executive details by employee code
    
    - **employee_code**: Employee's unique code
    """
    service = ExecutiveService(db)
    company_id = resolve_company_id(request)
    executive = service.get_executive_by_code(employee_code, company_id=company_id)
    if not executive:
        raise HTTPException(status_code=404, detail="Executive not found with this code")
    return executive

@router.put("/{executive_id}", response_model=ExecutiveResponse)
async def update_executive(
    request: Request,
    executive_id: int,
    executive_update: ExecutiveUpdate,
    db: Session = Depends(get_db)
):
    """
    Update executive details
    
    - **name**: Updated name (optional)
    - **email**: Updated email (optional)
    - **phone**: Updated phone (optional)
    - **designation**: Updated designation (optional)
    - **status**: Updated status (optional)
    - **branch_id**: Updated branch assignment (optional)
    """
    service = ExecutiveService(db)
    company_id = resolve_company_id(request)
    
    # Check if executive exists
    existing = service.get_executive_by_id(executive_id, company_id=company_id)
    if not existing:
        raise HTTPException(status_code=404, detail="Executive not found")
    
    # Check email uniqueness if email is being updated
    if executive_update.email and executive_update.email != existing.email:
        email_exists = service.get_executive_by_email(executive_update.email, company_id=company_id)
        if email_exists:
            raise HTTPException(
                status_code=400, 
                detail="Executive with this email already exists"
            )
    
    updated_executive = service.update_executive(executive_id, executive_update, company_id=company_id)
    return updated_executive

@router.delete("/{executive_id}")
async def deactivate_executive(
    request: Request,
    executive_id: int,
    db: Session = Depends(get_db)
):
    """
    Deactivate an executive (soft delete)
    
    - **executive_id**: Executive's unique identifier
    """
    service = ExecutiveService(db)
    company_id = resolve_company_id(request)
    success = service.deactivate_executive(executive_id, company_id=company_id)
    if not success:
        raise HTTPException(status_code=404, detail="Executive not found")
    return {
        "message": "Executive deactivated successfully",
        "executive_id": executive_id
    }

@router.post("/{executive_id}/reactivate", response_model=ExecutiveResponse)
async def reactivate_executive(
    request: Request,
    executive_id: int,
    db: Session = Depends(get_db)
):
    """
    Reactivate a deactivated executive
    
    - **executive_id**: Executive's unique identifier
    """
    service = ExecutiveService(db)
    company_id = resolve_company_id(request)
    executive = service.reactivate_executive(executive_id, company_id=company_id)
    if not executive:
        raise HTTPException(status_code=404, detail="Executive not found")
    return executive

@router.get("/{executive_id}/stats")
async def get_executive_stats(
    request: Request,
    executive_id: int,
    db: Session = Depends(get_db)
):
    """
    Get executive's expense statistics
    
    - **executive_id**: Executive's unique identifier
    - Returns total bills, total expenses, and category breakdown
    """
    service = ExecutiveService(db)
    company_id = resolve_company_id(request)
    executive = service.get_executive_by_id(executive_id, company_id=company_id)
    if not executive:
        raise HTTPException(status_code=404, detail="Executive not found")
    
    stats = service.get_executive_stats(executive_id, company_id=company_id)
    return stats

@router.post("/bulk", response_model=List[ExecutiveResponse])
async def bulk_create_executives(
    request: Request,
    executives: List[ExecutiveCreate],
    db: Session = Depends(get_db)
):
    """
    Create multiple executives at once
    
    - **executives**: List of executive objects to create
    """
    service = ExecutiveService(db)
    company_id = resolve_company_id(request)
    created_executives = []
    
    for executive in executives:
        try:
            new_exec = service.create_executive(executive, company_id=company_id)
            created_executives.append(new_exec)
        except Exception as e:
            # Log error but continue with others
            print(f"Error creating executive {executive.email}: {str(e)}")
    
    return created_executives

@router.get("/search/suggestions")
async def search_executive_suggestions(
    request: Request,
    query: str = Query(..., min_length=2, description="Search query"),
    limit: int = Query(5, ge=1, le=20, description="Max suggestions"),
    db: Session = Depends(get_db)
):
    """
    Get executive search suggestions for autocomplete
    
    - **query**: Search term (minimum 2 characters)
    - **limit**: Maximum number of suggestions
    """
    service = ExecutiveService(db)
    company_id = resolve_company_id(request)
    suggestions = service.search_executives(
        company_id=company_id,
        query=query,
        limit=limit
    )
    return suggestions