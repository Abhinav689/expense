from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, desc, func
from typing import Optional, List
from datetime import datetime
import os
import requests
from app.models.tag import Tag, TagSource
from app.models.expense import Bill
from app.schemas.tag import TagCreate, TagUpdate

class TagService:
    def __init__(self, db: Session):
        self.db = db
    
    def create_tag(self, tag_data: TagCreate, company_id: int) -> Tag:
        """
        Create a new tag/category
        
        Args:
            tag_data: Tag creation data
            company_id: Company ID
        
        Returns:
            Created tag object
        """
        # Check if tag with same name exists
        existing_tag = self.db.query(Tag).filter(
            Tag.company_id == company_id,
            Tag.name.ilike(tag_data.name)
        ).first()
        
        if existing_tag:
            if existing_tag.is_active:
                raise ValueError(f"Tag with name '{tag_data.name}' already exists")
            else:
                # Reactivate existing tag
                existing_tag.is_active = True
                existing_tag.description = tag_data.description or existing_tag.description
                existing_tag.source = tag_data.source or existing_tag.source
                existing_tag.updated_at = datetime.utcnow()
                self.db.commit()
                self.db.refresh(existing_tag)
                return existing_tag
        
        # Create new tag locally first
        new_tag = Tag(
            company_id=company_id,
            name=tag_data.name.strip(),
            description=tag_data.description,
            source=tag_data.source or TagSource.USER_CREATED,
            created_by_executive_id=tag_data.created_by_executive_id,
            is_active=True
        )
        
        self.db.add(new_tag)
        self.db.commit()
        self.db.refresh(new_tag)

        # Best-effort sync to Bizwy backend
        self._create_tag_in_bizwy(
            tag_name=new_tag.name,
            company_id=company_id,
            loggedin_user_id=tag_data.loggedin_user_id or tag_data.created_by_executive_id,
            loggedin_user_type=tag_data.loggedin_user_type,
        )
        return new_tag

    def _create_tag_in_bizwy(
        self,
        tag_name: str,
        company_id: int,
        loggedin_user_id: Optional[int] = None,
        loggedin_user_type: Optional[int] = None,
    ) -> None:
        """Best-effort tag creation in Bizwy backend (non-blocking)."""
        base_url = os.getenv("BIZWY_BASE_URL", "").rstrip("/")
        if not base_url:
            return

        endpoint = f"{base_url}/addUniversalTags.php"
        bizwy_company_id = (
            os.getenv("BIZWY_COMPANY_ID")
            or os.getenv("USER_COMPANY_ID")
            or os.getenv("userCompanyID")
            or str(company_id)
        )
        bizwy_user_id = str(
            loggedin_user_id
            or os.getenv("BIZWY_USER_ID")
            or os.getenv("LOGGEDIN_USER_ID")
            or os.getenv("USER_ID")
            or os.getenv("userID")
            or "1"
        )
        bizwy_user_type = str(
            loggedin_user_type
            or os.getenv("BIZWY_USER_TYPE")
            or os.getenv("LOGGEDIN_USER_TYPE")
            or os.getenv("USER_TYPE")
            or os.getenv("userType")
            or "1"
        )
        payload = {
            "loggedin_user_id": bizwy_user_id,
            "loggedin_user_type": bizwy_user_type,
            "company_id": bizwy_company_id,
            "name": tag_name,
        }
        try:
            requests.post(endpoint, data=payload, timeout=10)
        except Exception:
            # Local DB remains source of truth even if Bizwy sync fails.
            return
    
    def get_tag_by_id(self, tag_id: int, company_id: int) -> Optional[Tag]:
        """
        Get tag by ID
        """
        return self.db.query(Tag).filter(
            Tag.id == tag_id,
            Tag.company_id == company_id
        ).first()
    
    def get_tag_by_name(self, name: str, company_id: int) -> Optional[Tag]:
        """
        Get tag by name (case-insensitive)
        """
        return self.db.query(Tag).filter(
            Tag.company_id == company_id,
            Tag.name.ilike(name.strip())
        ).first()
    
    def list_tags(
        self, 
        company_id: int, 
        include_inactive: bool = False,
        source: Optional[str] = None,
        search: Optional[str] = None,
        sort_by: str = "name",
        sort_order: str = "asc"
    ) -> List[Tag]:
        """
        List all tags with optional filters
        """
        query = self.db.query(Tag).filter(Tag.company_id == company_id)
        
        # Filter active/inactive
        if not include_inactive:
            query = query.filter(Tag.is_active == True)
        
        # Filter by source
        if source:
            query = query.filter(Tag.source == source)
        
        # Search by name or description
        if search:
            search_term = f"%{search}%"
            query = query.filter(
                or_(
                    Tag.name.ilike(search_term),
                    Tag.description.ilike(search_term)
                )
            )
        
        # Apply sorting
        sort_column = getattr(Tag, sort_by, Tag.name)
        if sort_order == "desc":
            query = query.order_by(desc(sort_column))
        else:
            query = query.order_by(sort_column)
        
        return query.all()

    def list_tags_from_bizwy(
        self,
        company_id: int,
        include_inactive: bool = False,
        search: Optional[str] = None,
    ) -> List[dict]:
        """Fetch tags from Bizwy API with local fallback."""
        base_url = os.getenv("BIZWY_BASE_URL", "").rstrip("/")
        if not base_url:
            return [self._to_tag_response(tag) for tag in self.list_tags(company_id, include_inactive, search=search)]

        endpoint = f"{base_url}/listCustomTags.php"
        bizwy_company_id = (
            os.getenv("BIZWY_COMPANY_ID")
            or os.getenv("USER_COMPANY_ID")
            or os.getenv("userCompanyID")
            or str(company_id)
        )
        bizwy_user_id = (
            os.getenv("BIZWY_USER_ID")
            or os.getenv("LOGGEDIN_USER_ID")
            or os.getenv("USER_ID")
            or os.getenv("userID")
            or "1"
        )
        payload = {
            "loggedin_user_id": bizwy_user_id,
            "loggedin_user_type": (
                os.getenv("BIZWY_USER_TYPE")
                or os.getenv("LOGGEDIN_USER_TYPE")
                or os.getenv("USER_TYPE")
                or os.getenv("userType")
                or "1"
            ),
            "company_id": bizwy_company_id,
            "module_id": 0,
            "offset": 0,
            "limit": 10000,
        }

        try:
            response = requests.post(endpoint, data=payload, timeout=10)
            response.raise_for_status()
            data = response.json()

            if isinstance(data, dict):
                if data.get("error_flag") is True:
                    raise ValueError(data.get("error_message", "Bizwy tags call failed"))
                items = (
                    data.get("tags")
                    or data.get("data")
                    or data.get("results")
                    or data.get("custom_tags")
                    or []
                )
            elif isinstance(data, list):
                items = data
            else:
                items = []

            tags = []
            for item in items:
                if search and search.lower() not in str(item.get("name") or item.get("tag_name") or "").lower():
                    continue
                is_active = bool(item.get("is_active", True))
                if not include_inactive and not is_active:
                    continue
                tags.append(
                    {
                        "id": int(item.get("id") or item.get("tag_id") or 0),
                        "company_id": int(item.get("company_id") or company_id),
                        "name": str(item.get("name") or item.get("tag_name") or "Unnamed"),
                        "description": item.get("description"),
                        "source": str(item.get("source") or "USER_CREATED"),
                        "is_active": is_active,
                        "created_at": datetime.utcnow(),
                        "updated_at": datetime.utcnow(),
                    }
                )
            return tags
        except Exception:
            return [self._to_tag_response(tag) for tag in self.list_tags(company_id, include_inactive, search=search)]

    def _to_tag_response(self, tag: Tag) -> dict:
        return {
            "id": tag.id,
            "company_id": tag.company_id,
            "name": tag.name,
            "description": tag.description,
            "source": tag.source.value if hasattr(tag.source, "value") else str(tag.source),
            "is_active": tag.is_active,
            "created_at": tag.created_at,
            "updated_at": tag.updated_at,
        }
    
    def update_tag(self, tag_id: int, tag_update: TagUpdate, company_id: int) -> Optional[Tag]:
        """
        Update tag details
        """
        tag = self.get_tag_by_id(tag_id, company_id)
        if not tag:
            return None
        
        # Check name uniqueness if name is being updated
        if tag_update.name and tag_update.name != tag.name:
            existing = self.get_tag_by_name(tag_update.name, company_id)
            if existing and existing.id != tag_id:
                raise ValueError(f"Tag with name '{tag_update.name}' already exists")
        
        # Update fields
        update_data = tag_update.dict(exclude_unset=True)
        for key, value in update_data.items():
            setattr(tag, key, value)
        
        tag.updated_at = datetime.utcnow()
        self.db.commit()
        self.db.refresh(tag)
        return tag
    
    def delete_tag(self, tag_id: int, company_id: int) -> bool:
        """
        Soft delete a tag (deactivate)
        """
        tag = self.get_tag_by_id(tag_id, company_id)
        if not tag:
            return False
        
        # Check if tag is in use
        bills_using_tag = self.db.query(Bill).filter(
            Bill.tag_id == tag_id,
            Bill.deleted_at.is_(None)
        ).count()
        
        if bills_using_tag > 0:
            # Don't delete, just deactivate
            tag.is_active = False
            tag.updated_at = datetime.utcnow()
            self.db.commit()
        else:
            # Can hard delete if no bills are using it
            self.db.delete(tag)
            self.db.commit()
        
        return True
    
    def reactivate_tag(self, tag_id: int, company_id: int) -> Optional[Tag]:
        """
        Reactivate a deactivated tag
        """
        tag = self.db.query(Tag).filter(
            Tag.id == tag_id,
            Tag.company_id == company_id
        ).first()
        
        if not tag:
            return None
        
        tag.is_active = True
        tag.updated_at = datetime.utcnow()
        self.db.commit()
        self.db.refresh(tag)
        return tag
    
    def get_or_create_tag(
        self, 
        name: str, 
        company_id: int, 
        source: str = TagSource.USER_CREATED,
        executive_id: Optional[int] = None
    ) -> Tag:
        """
        Get existing tag or create a new one
        """
        tag = self.get_tag_by_name(name, company_id)
        
        if tag:
            if not tag.is_active:
                tag = self.reactivate_tag(tag.id, company_id)
            return tag
        
        # Create new tag
        new_tag = Tag(
            company_id=company_id,
            name=name.strip(),
            source=source,
            created_by_executive_id=executive_id
        )
        
        self.db.add(new_tag)
        self.db.commit()
        self.db.refresh(new_tag)
        return new_tag
    
    def get_tags_with_bill_count(
        self, 
        company_id: int,
        executive_id: Optional[int] = None
    ) -> List[dict]:
        """
        Get tags with their bill count
        """
        query = self.db.query(
            Tag,
            func.count(Bill.id).label('bill_count'),
            func.coalesce(func.sum(Bill.total_amount), 0).label('total_amount')
        ).outerjoin(
            Bill, 
            and_(
                Bill.tag_id == Tag.id,
                Bill.deleted_at.is_(None)
            )
        ).filter(
            Tag.company_id == company_id,
            Tag.is_active == True
        )
        
        if executive_id:
            query = query.filter(Bill.executive_id == executive_id)
        
        results = query.group_by(Tag.id).order_by(desc('bill_count')).all()
        
        return [
            {
                "id": tag.id,
                "name": tag.name,
                "description": tag.description,
                "source": tag.source.value if tag.source else None,
                "bill_count": count,
                "total_amount": float(amount) if amount else 0,
                "created_at": tag.created_at
            }
            for tag, count, amount in results
        ]
    
    def get_popular_tags(
        self, 
        company_id: int, 
        limit: int = 10,
        executive_id: Optional[int] = None
    ) -> List[Tag]:
        """
        Get most used tags
        """
        query = self.db.query(
            Tag,
            func.count(Bill.id).label('usage_count')
        ).join(
            Bill,
            and_(
                Bill.tag_id == Tag.id,
                Bill.deleted_at.is_(None)
            )
        ).filter(
            Tag.company_id == company_id,
            Tag.is_active == True
        )
        
        if executive_id:
            query = query.filter(Bill.executive_id == executive_id)
        
        results = query.group_by(Tag.id).order_by(desc('usage_count')).limit(limit).all()
        
        return [tag for tag, _ in results]
    
    def merge_tags(
        self, 
        source_tag_id: int, 
        target_tag_id: int, 
        company_id: int
    ) -> bool:
        """
        Merge two tags: move all bills from source to target and deactivate source
        """
        source_tag = self.get_tag_by_id(source_tag_id, company_id)
        target_tag = self.get_tag_by_id(target_tag_id, company_id)
        
        if not source_tag or not target_tag:
            return False
        
        # Update all bills using source tag to target tag
        self.db.query(Bill).filter(
            Bill.tag_id == source_tag_id,
            Bill.company_id == company_id
        ).update({Bill.tag_id: target_tag_id})
        
        # Deactivate source tag
        source_tag.is_active = False
        source_tag.updated_at = datetime.utcnow()
        
        self.db.commit()
        return True
    
    def get_tag_suggestions(
        self, 
        company_id: int, 
        query: str, 
        limit: int = 5
    ) -> List[dict]:
        """
        Get tag suggestions for autocomplete
        """
        tags = self.db.query(Tag).filter(
            Tag.company_id == company_id,
            Tag.is_active == True,
            Tag.name.ilike(f"%{query}%")
        ).limit(limit).all()
        
        return [
            {
                "id": tag.id,
                "name": tag.name,
                "description": tag.description
            }
            for tag in tags
        ]
    
    def create_default_tags(self, company_id: int) -> List[Tag]:
        """
        Create default set of tags for a company
        """
        default_tags = [
            {"name": "Travel", "description": "Travel related expenses", "source": TagSource.PREDEFINED},
            {"name": "Food & Dining", "description": "Food and dining expenses", "source": TagSource.PREDEFINED},
            {"name": "Office Supplies", "description": "Office supplies and stationery", "source": TagSource.PREDEFINED},
            {"name": "Utilities", "description": "Utility bills and payments", "source": TagSource.PREDEFINED},
            {"name": "Rent", "description": "Rent and lease payments", "source": TagSource.PREDEFINED},
            {"name": "Salary", "description": "Salary and wages", "source": TagSource.PREDEFINED},
            {"name": "Marketing", "description": "Marketing and advertising", "source": TagSource.PREDEFINED},
            {"name": "Maintenance", "description": "Maintenance and repairs", "source": TagSource.PREDEFINED},
            {"name": "Software", "description": "Software and subscriptions", "source": TagSource.PREDEFINED},
            {"name": "Healthcare", "description": "Medical and healthcare expenses", "source": TagSource.PREDEFINED},
            {"name": "Transportation", "description": "Transportation and fuel expenses", "source": TagSource.PREDEFINED},
            {"name": "Entertainment", "description": "Entertainment and recreation", "source": TagSource.PREDEFINED},
            {"name": "Insurance", "description": "Insurance payments", "source": TagSource.PREDEFINED},
            {"name": "Education", "description": "Training and education expenses", "source": TagSource.PREDEFINED},
            {"name": "Other", "description": "Other miscellaneous expenses", "source": TagSource.PREDEFINED}
        ]
        
        created_tags = []
        for tag_data in default_tags:
            try:
                tag = self.get_or_create_tag(
                    name=tag_data["name"],
                    company_id=company_id,
                    source=tag_data["source"]
                )
                # Update description if needed
                if not tag.description:
                    tag.description = tag_data["description"]
                    self.db.commit()
                created_tags.append(tag)
            except Exception as e:
                print(f"Error creating tag {tag_data['name']}: {str(e)}")
        
        return created_tags
    
    def get_tag_analytics(
        self, 
        company_id: int,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None
    ) -> dict:
        """
        Get analytics for tags including spending trends
        """
        query = self.db.query(
            Tag.name,
            Tag.id,
            func.count(Bill.id).label('bill_count'),
            func.sum(Bill.total_amount).label('total_spent'),
            func.avg(Bill.total_amount).label('avg_amount')
        ).join(
            Bill,
            and_(
                Bill.tag_id == Tag.id,
                Bill.deleted_at.is_(None),
                Bill.transaction_type == 'OUT'
            )
        ).filter(
            Tag.company_id == company_id,
            Tag.is_active == True
        )
        
        if start_date:
            query = query.filter(Bill.bill_date >= start_date)
        if end_date:
            query = query.filter(Bill.bill_date <= end_date)
        
        results = query.group_by(Tag.id, Tag.name).order_by(desc('total_spent')).all()
        
        total_spending = sum(float(r[3]) for r in results if r[3])
        
        return {
            "tag_breakdown": [
                {
                    "id": r[1],
                    "name": r[0],
                    "bill_count": r[2],
                    "total_spent": float(r[3]) if r[3] else 0,
                    "average_amount": float(r[4]) if r[4] else 0,
                    "percentage": round((float(r[3]) / total_spending * 100), 2) if total_spending > 0 and r[3] else 0
                }
                for r in results
            ],
            "total_spending": total_spending,
            "total_categories": len(results)
        }
    
    def bulk_create_tags(
        self, 
        tags_data: List[TagCreate], 
        company_id: int
    ) -> List[Tag]:
        """
        Create multiple tags at once
        """
        created_tags = []
        errors = []
        
        for tag_data in tags_data:
            try:
                tag = self.create_tag(tag_data, company_id)
                created_tags.append(tag)
            except Exception as e:
                errors.append({
                    "name": tag_data.name,
                    "error": str(e)
                })
        
        return created_tags