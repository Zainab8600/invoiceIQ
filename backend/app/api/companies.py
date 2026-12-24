
from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_current_membership, require_roles
from app.database import get_db
from app.models import Company, Membership

router = APIRouter(prefix="/companies", tags=["Companies"])


@router.get("/current")
async def get_current_company(
    membership: Membership = Depends(get_current_membership),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Company).where(Company.id == membership.company_id)
    )
    company = result.scalar_one()

    return {
        "company_id": str(company.id),
        "company_name": company.name,
        "currency": company.currency,
        "role": membership.role,
    }


@router.get("/admin-check")
async def admin_check(
    membership: Membership = Depends(require_roles("admin")),
):
    return {
        "message": "Admin access granted",
        "role": membership.role,
    }
