from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, desc, func
from typing import Optional, List
from datetime import datetime, timedelta
import os
import math
import requests
import logging
from app.models.executive import Executive
from app.models.expense import Bill
from app.schemas.executive import (
    ExecutiveCreate, 
    ExecutiveUpdate, 
    ExecutiveResponse,
    ExecutiveListResponse,
    ExecutiveStats
)

logger = logging.getLogger(__name__)

class ExecutiveService:
    def __init__(self, db: Session):
        self.db = db
    
    def create_executive(self, executive_data: ExecutiveCreate, company_id: int) -> Executive:
        """Create a new executive"""
        new_executive = Executive(
            company_id=company_id,
            name=executive_data.name,
            email=executive_data.email,
            phone=executive_data.phone,
            employee_code=executive_data.employee_code,
            designation=executive_data.designation,
            status="ACTIVE"
        )
        
        self.db.add(new_executive)
        self.db.commit()
        self.db.refresh(new_executive)
        return new_executive
    
    def get_executive_by_id(self, executive_id: int, company_id: int) -> Optional[Executive]:
        """Get executive by ID"""
        return self.db.query(Executive).filter(
            Executive.id == executive_id,
            Executive.company_id == company_id
        ).first()
    
    def get_executive_by_email(self, email: str, company_id: int) -> Optional[Executive]:
        """Get executive by email"""
        return self.db.query(Executive).filter(
            Executive.email == email,
            Executive.company_id == company_id
        ).first()
    
    def get_executive_by_code(self, employee_code: str, company_id: int) -> Optional[Executive]:
        """Get executive by employee code"""
        return self.db.query(Executive).filter(
            Executive.employee_code == employee_code,
            Executive.company_id == company_id
        ).first()
    
    def list_executives(
        self,
        company_id: int,
        page: int = 1,
        page_size: int = 20,
        search: Optional[str] = None,
        status: Optional[str] = None
    ) -> ExecutiveListResponse:
        """List executives with filters and pagination"""
        query = self.db.query(Executive).filter(
            Executive.company_id == company_id
        )
        
        # Apply filters
        if search:
            search_term = f"%{search}%"
            query = query.filter(
                or_(
                    Executive.name.ilike(search_term),
                    Executive.email.ilike(search_term),
                    Executive.phone.ilike(search_term),
                    Executive.employee_code.ilike(search_term)
                )
            )
        
        if status:
            query = query.filter(Executive.status == status)
        
        # Get total count
        total = query.count()
        total_pages = math.ceil(total / page_size) if total > 0 else 0
        
        # Paginate and sort
        executives = query.order_by(Executive.name) \
                          .offset((page - 1) * page_size) \
                          .limit(page_size) \
                          .all()
        
        return ExecutiveListResponse(
            executives=executives,
            total=total,
            page=page,
            page_size=page_size,
            total_pages=total_pages
        )

    def list_executives_from_bizwy(
        self,
        company_id: int,
        page: int = 1,
        page_size: int = 20,
        search: Optional[str] = None,
        status: Optional[str] = None,
        loggedin_user_id: Optional[int] = None,
        loggedin_user_type: Optional[int] = None,
    ) -> ExecutiveListResponse:
        """Fetch executives from Bizwy API with local fallback."""
        base_url = os.getenv("BIZWY_BASE_URL", "").rstrip("/")
        if not base_url:
            return self.list_executives(company_id, page, page_size, search, status)

        endpoint = f"{base_url}/user/listUsers.php"
        bizwy_company_id = (
            os.getenv("BIZWY_COMPANY_ID")
            or os.getenv("USER_COMPANY_ID")
            or os.getenv("userCompanyID")
            or str(company_id)
        )
        resolved_bizwy_user_id = (
            loggedin_user_id
            or os.getenv("BIZWY_USER_ID")
            or os.getenv("LOGGEDIN_USER_ID")
            or os.getenv("USER_ID")
            or os.getenv("userID")
        )
        resolved_bizwy_user_type = (
            loggedin_user_type
            or os.getenv("BIZWY_USER_TYPE")
            or os.getenv("LOGGEDIN_USER_TYPE")
            or os.getenv("USER_TYPE")
            or os.getenv("userType")
        )
        if not resolved_bizwy_user_id or not resolved_bizwy_user_type:
            logger.warning(
                "Skipping Bizwy executives call because logged-in user context is missing. company_id=%s",
                bizwy_company_id,
            )
            return self.list_executives(company_id, page, page_size, search, status)

        bizwy_user_id = str(resolved_bizwy_user_id)
        bizwy_loggedin_user_type = str(resolved_bizwy_user_type)
        bizwy_target_user_type = int(
            os.getenv("BIZWY_EXECUTIVE_USER_TYPE")
            or os.getenv("EXECUTIVE_USER_TYPE")
            or "4"
        )
        payload = {
            "loggedin_user_id": bizwy_user_id,
            "user_type": bizwy_target_user_type,
            "company_id": bizwy_company_id,
            "loggedin_user_type": bizwy_loggedin_user_type,
            "Offset": max((page - 1) * page_size, 0),
            "limit": page_size,
            "search_param": "name",
            "user_search": search or "",
            "module_id": "2",
        }
        if status:
            payload["status"] = status

        try:
            response = requests.post(endpoint, data=payload, timeout=10)
            response.raise_for_status()
            data = response.json()

            if isinstance(data, dict):
                if data.get("error_flag") is True:
                    logger.warning(
                        "Bizwy executives call returned error_flag=true. endpoint=%s company_id=%s error=%s",
                        endpoint,
                        bizwy_company_id,
                        data.get("error_message"),
                    )
                    raise ValueError(data.get("error_message", "Bizwy executives call failed"))
                raw_items = (
                    data.get("users")
                    or data.get("data")
                    or data.get("results")
                    or data.get("user_list")
                    or []
                )
            elif isinstance(data, list):
                raw_items = data
            else:
                raw_items = []

            executives = []
            for item in raw_items:
                executives.append(
                    ExecutiveResponse(
                        id=int(item.get("id") or item.get("user_id") or 0),
                        company_id=int(item.get("company_id") or company_id),
                        name=str(item.get("name") or item.get("full_name") or "Unknown"),
                        email=item.get("email"),
                        phone=item.get("phone") or item.get("mobile"),
                        employee_code=item.get("employee_code"),
                        designation=item.get("designation"),
                        status=str(item.get("status") or "ACTIVE"),
                        created_at=datetime.utcnow(),
                        updated_at=datetime.utcnow(),
                    )
                )

            total = data.get("total") if isinstance(data, dict) else len(executives)
            total = int(total) if total is not None else len(executives)
            total_pages = math.ceil(total / page_size) if total > 0 else 0

            if not executives:
                candidate_ids: list[int] = []
                for value in [
                    loggedin_user_id,
                    bizwy_user_id,
                    os.getenv("BIZWY_FALLBACK_EXECUTIVE_ID"),
                ]:
                    try:
                        if value is not None:
                            parsed = int(value)
                            if parsed not in candidate_ids:
                                candidate_ids.append(parsed)
                    except (TypeError, ValueError):
                        continue

                for candidate_id in candidate_ids:
                    one_exec = self._fetch_notification_user_by_id(
                        executive_id=candidate_id,
                        company_id=company_id,
                    )
                    if one_exec:
                        return ExecutiveListResponse(
                            executives=[one_exec],
                            total=1,
                            page=page,
                            page_size=page_size,
                            total_pages=1,
                        )

            return ExecutiveListResponse(
                executives=executives,
                total=total,
                page=page,
                page_size=page_size,
                total_pages=total_pages,
            )
        except Exception as exc:
            logger.exception(
                "Bizwy executives fetch failed. endpoint=%s company_id=%s loggedin_user_id=%s",
                endpoint,
                bizwy_company_id,
                bizwy_user_id,
            )
            # Prefer local fallback over silent empty response.
            return self.list_executives(
                company_id=company_id,
                page=page,
                page_size=page_size,
                search=search,
                status=status,
            )

    def _parse_notification_user(
        self,
        data: dict,
        fallback_company_id: int,
    ) -> Optional[ExecutiveResponse]:
        """
        Parse notification API user payload into ExecutiveResponse.
        Expected shape:
        {"error_flag": false, "data": {...user...}}
        """
        if not isinstance(data, dict):
            return None
        if data.get("error_flag") is True:
            return None
        user = data.get("data")
        if not isinstance(user, dict):
            return None

        companies = user.get("companies") or []
        active_company = next(
            (
                item for item in companies
                if str(item.get("status")) in {"1", "true", "True"}
            ),
            None,
        )
        company_id = int(
            (active_company or {}).get("company_id")
            or fallback_company_id
        )

        first_name = (user.get("first_name") or "").strip()
        last_name = (user.get("last_name") or "").strip()
        full_name = f"{first_name} {last_name}".strip() or "Unknown"
        login = user.get("login") or {}

        return ExecutiveResponse(
            id=int(user.get("user_id") or user.get("id") or 0),
            company_id=company_id,
            name=full_name,
            email=login.get("email"),
            phone=login.get("user_mobile") or user.get("mobile") or user.get("phone"),
            employee_code=str(user.get("employee_code")) if user.get("employee_code") else None,
            designation=user.get("designation"),
            status="ACTIVE" if str(user.get("user_status", 1)) == "1" else "INACTIVE",
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow(),
        )

    def _fetch_notification_user_by_id(
        self,
        executive_id: int,
        company_id: int,
    ) -> Optional[ExecutiveResponse]:
        """Fetch one executive from Bizwy notification API."""
        notification_base_url = os.getenv("BIZWY_NOTIFICATION_URL", "").rstrip("/")
        if not notification_base_url:
            return None

        endpoint = f"{notification_base_url}/users/{executive_id}"
        try:
            response = requests.get(endpoint, timeout=10)
            response.raise_for_status()
            parsed = self._parse_notification_user(response.json(), company_id)
            if parsed and parsed.id == executive_id:
                return parsed
        except Exception:
            logger.exception(
                "Bizwy notification user lookup failed. endpoint=%s executive_id=%s",
                endpoint,
                executive_id,
            )
        return None

    def get_executive_from_bizwy_by_id(
        self,
        executive_id: int,
        company_id: int,
    ) -> Optional[ExecutiveResponse]:
        """
        Fetch a specific executive from Bizwy by id.
        Returns None when not found or when Bizwy is not configured/reachable.
        """
        # 1) Try notification API direct lookup first. This matches payloads like:
        #    /notification/api/v1/users/{id}
        parsed = self._fetch_notification_user_by_id(
            executive_id=executive_id,
            company_id=company_id,
        )
        if parsed:
            return parsed

        # 2) Pull a broad page from listUsers.php and filter by id.
        result = self.list_executives_from_bizwy(
            company_id=company_id,
            page=1,
            page_size=10000,
            search=None,
            status=None,
            # Prefer using the target executive as the caller context when needed.
            loggedin_user_id=executive_id,
        )
        for executive in result.executives:
            if executive.id == executive_id:
                return executive
        return None
    
    def update_executive(
        self, 
        executive_id: int, 
        executive_update: ExecutiveUpdate, 
        company_id: int
    ) -> Optional[Executive]:
        """Update executive details"""
        executive = self.get_executive_by_id(executive_id, company_id)
        if not executive:
            return None
        
        update_data = executive_update.dict(exclude_unset=True)
        for key, value in update_data.items():
            setattr(executive, key, value)
        
        executive.updated_at = datetime.utcnow()
        self.db.commit()
        self.db.refresh(executive)
        return executive
    
    def deactivate_executive(self, executive_id: int, company_id: int) -> bool:
        """Deactivate an executive (soft delete)"""
        executive = self.get_executive_by_id(executive_id, company_id)
        if not executive:
            return False
        
        executive.status = "INACTIVE"
        executive.updated_at = datetime.utcnow()
        self.db.commit()
        return True
    
    def reactivate_executive(self, executive_id: int, company_id: int) -> Optional[Executive]:
        """Reactivate a deactivated executive"""
        executive = self.get_executive_by_id(executive_id, company_id)
        if not executive:
            return None
        
        executive.status = "ACTIVE"
        executive.updated_at = datetime.utcnow()
        self.db.commit()
        self.db.refresh(executive)
        return executive
    
    def get_executive_stats(self, executive_id: int, company_id: int) -> ExecutiveStats:
        """Get executive's expense statistics"""
        current_month = datetime.now().replace(day=1).date()
        last_month = (current_month - timedelta(days=1)).replace(day=1)
        
        # Total bills
        total_bills_query = self.db.query(Bill).filter(
            Bill.executive_id == executive_id,
            Bill.company_id == company_id,
            Bill.deleted_at.is_(None)
        )
        
        total_bills = total_bills_query.count()
        
        # Total expenses
        total_expenses = self.db.query(
            func.coalesce(func.sum(Bill.total_amount), 0)
        ).filter(
            Bill.executive_id == executive_id,
            Bill.company_id == company_id,
            Bill.transaction_type == 'OUT',
            Bill.deleted_at.is_(None)
        ).scalar()
        
        # Total income
        total_income = self.db.query(
            func.coalesce(func.sum(Bill.total_amount), 0)
        ).filter(
            Bill.executive_id == executive_id,
            Bill.company_id == company_id,
            Bill.transaction_type == 'IN',
            Bill.deleted_at.is_(None)
        ).scalar()
        
        # This month expenses
        this_month_expenses = self.db.query(
            func.coalesce(func.sum(Bill.total_amount), 0)
        ).filter(
            Bill.executive_id == executive_id,
            Bill.company_id == company_id,
            Bill.transaction_type == 'OUT',
            Bill.bill_date >= current_month,
            Bill.deleted_at.is_(None)
        ).scalar()
        
        # Last month expenses
        last_month_expenses = self.db.query(
            func.coalesce(func.sum(Bill.total_amount), 0)
        ).filter(
            Bill.executive_id == executive_id,
            Bill.company_id == company_id,
            Bill.transaction_type == 'OUT',
            Bill.bill_date >= last_month,
            Bill.bill_date < current_month,
            Bill.deleted_at.is_(None)
        ).scalar()
        
        # Categories used
        categories_used = self.db.query(
            func.count(func.distinct(Bill.tag_id))
        ).filter(
            Bill.executive_id == executive_id,
            Bill.company_id == company_id,
            Bill.deleted_at.is_(None)
        ).scalar()
        
        # Average bill amount
        avg_bill = total_expenses / total_bills if total_bills > 0 else 0
        
        executive = self.get_executive_by_id(executive_id, company_id)
        
        return ExecutiveStats(
            executive_id=executive_id,
            executive_name=executive.name if executive else "Unknown",
            total_bills=total_bills,
            total_expenses=float(total_expenses),
            total_income=float(total_income),
            average_bill_amount=float(avg_bill),
            categories_used=categories_used or 0,
            this_month_expenses=float(this_month_expenses),
            last_month_expenses=float(last_month_expenses)
        )
    
    def search_executives(
        self, 
        company_id: int, 
        query: str, 
        limit: int = 5
    ) -> List[dict]:
        """Search executives for autocomplete"""
        search_term = f"%{query}%"
        executives = self.db.query(Executive).filter(
            Executive.company_id == company_id,
            Executive.status == 'ACTIVE',
            or_(
                Executive.name.ilike(search_term),
                Executive.email.ilike(search_term),
                Executive.employee_code.ilike(search_term)
            )
        ).limit(limit).all()
        
        return [
            {
                "id": exec.id,
                "name": exec.name,
                "email": exec.email,
                "employee_code": exec.employee_code
            }
            for exec in executives
        ]
    
    def get_executives_by_branch(self, branch_id: int, company_id: int) -> List[Executive]:
        """Get all executives in a branch"""
        return self.db.query(Executive).filter(
            Executive.company_id == company_id,
            Executive.branch_id == branch_id,
            Executive.status == 'ACTIVE'
        ).order_by(Executive.name).all()