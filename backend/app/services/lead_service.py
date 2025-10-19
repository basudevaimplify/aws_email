"""Lead service for managing lead operations."""
from supabase import Client
from app.models.lead import LeadCreate, LeadUpdate, Lead
from typing import List, Optional, Dict, Any
from fastapi import HTTPException
import logging
from uuid import UUID

logger = logging.getLogger(__name__)


class LeadService:
    """Service for managing leads with Supabase."""
    
    def __init__(self, supabase: Client):
        self.supabase = supabase
    
    async def create_lead(self, lead_data: LeadCreate, user_id: str) -> Dict[str, Any]:
        """Create a new lead."""
        try:
            response = self.supabase.table("leads").insert({
                **lead_data.model_dump(),
                "user_id": user_id
            }).execute()
            
            if response.data:
                return response.data[0]
            else:
                raise HTTPException(status_code=400, detail="Failed to create lead")
                
        except Exception as e:
            logger.error(f"Create lead error: {e}")
            raise HTTPException(status_code=400, detail=str(e))
    
    async def get_leads(
        self, 
        user_id: str, 
        limit: int = 100, 
        offset: int = 0,
        status: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """Get all leads for user with pagination and filtering."""
        try:
            query = self.supabase.table("leads")\
                .select("*")\
                .eq("user_id", user_id)\
                .range(offset, offset + limit - 1)\
                .order("created_at", desc=True)
            
            if status:
                query = query.eq("status", status)
            
            response = query.execute()
            return response.data or []
            
        except Exception as e:
            logger.error(f"Get leads error: {e}")
            raise HTTPException(status_code=400, detail=str(e))
    
    async def get_lead(self, lead_id: str, user_id: str) -> Dict[str, Any]:
        """Get specific lead by ID."""
        try:
            response = self.supabase.table("leads")\
                .select("*")\
                .eq("id", lead_id)\
                .eq("user_id", user_id)\
                .single()\
                .execute()
            
            if response.data:
                return response.data
            else:
                raise HTTPException(status_code=404, detail="Lead not found")
            
        except Exception as e:
            logger.error(f"Get lead error: {e}")
            raise HTTPException(status_code=404, detail="Lead not found")
    
    async def update_lead(
        self, 
        lead_id: str, 
        lead_data: LeadUpdate, 
        user_id: str
    ) -> Dict[str, Any]:
        """Update lead information."""
        try:
            update_data = lead_data.model_dump(exclude_unset=True)
            if not update_data:
                raise HTTPException(status_code=400, detail="No data to update")
            
            response = self.supabase.table("leads")\
                .update(update_data)\
                .eq("id", lead_id)\
                .eq("user_id", user_id)\
                .execute()
            
            if response.data:
                return response.data[0]
            else:
                raise HTTPException(status_code=404, detail="Lead not found")
                
        except Exception as e:
            logger.error(f"Update lead error: {e}")
            raise HTTPException(status_code=400, detail=str(e))
    
    async def delete_lead(self, lead_id: str, user_id: str) -> Dict[str, str]:
        """Delete lead."""
        try:
            response = self.supabase.table("leads")\
                .delete()\
                .eq("id", lead_id)\
                .eq("user_id", user_id)\
                .execute()
            
            if response.data:
                return {"message": "Lead deleted successfully"}
            else:
                raise HTTPException(status_code=404, detail="Lead not found")
            
        except Exception as e:
            logger.error(f"Delete lead error: {e}")
            raise HTTPException(status_code=400, detail=str(e))
    
    async def bulk_create_leads(
        self, 
        leads_data: List[LeadCreate], 
        user_id: str
    ) -> List[Dict[str, Any]]:
        """Create multiple leads from CSV upload."""
        try:
            # Prepare data for bulk insert
            insert_data = []
            for lead in leads_data:
                insert_data.append({
                    **lead.model_dump(),
                    "user_id": user_id
                })
            
            response = self.supabase.table("leads").insert(insert_data).execute()
            
            if response.data:
                return response.data
            else:
                raise HTTPException(status_code=400, detail="Failed to create leads")
                
        except Exception as e:
            logger.error(f"Bulk create leads error: {e}")
            raise HTTPException(status_code=400, detail=str(e))
    
    async def get_leads_count(self, user_id: str, status: Optional[str] = None) -> int:
        """Get total count of leads for user."""
        try:
            query = self.supabase.table("leads")\
                .select("id", count="exact")\
                .eq("user_id", user_id)
            
            if status:
                query = query.eq("status", status)
            
            response = query.execute()
            return response.count or 0
            
        except Exception as e:
            logger.error(f"Get leads count error: {e}")
            return 0
    
    async def search_leads(
        self, 
        user_id: str, 
        search_term: str, 
        limit: int = 50
    ) -> List[Dict[str, Any]]:
        """Search leads by name, email, or company."""
        try:
            response = self.supabase.table("leads")\
                .select("*")\
                .eq("user_id", user_id)\
                .or_(f"name.ilike.%{search_term}%,email.ilike.%{search_term}%,company.ilike.%{search_term}%")\
                .limit(limit)\
                .execute()
            
            return response.data or []
            
        except Exception as e:
            logger.error(f"Search leads error: {e}")
            raise HTTPException(status_code=400, detail=str(e))