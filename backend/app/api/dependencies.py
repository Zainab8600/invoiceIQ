
from uuid import UUID

from fastapi import Depends, Header, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.auth import get_current_user
from app.database import get_db
from app.models import Membership, User


async def get_current_membership(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    company_id: UUID | None = Header(default=None, alias="X-Company-ID"),
):
    query = select(Membership).where(
        Membership.user_id == current_user.id
    )

    if company_id is not None:
        query = query.where(Membership.company_id == company_id)

    query = query.order_by(Membership.created_at).limit(1)

    result = await db.execute(query)
    membership = result.scalar_one_or_none()

    if not membership:
        raise HTTPException(
            status_code=403,
            detail="You do not belong to this company",
        )

    return membership


def require_roles(*allowed_roles: str):
    async def role_checker(
        membership: Membership = Depends(get_current_membership),
    ):
        if membership.role not in allowed_roles:
            raise HTTPException(
                status_code=403,
                detail="You do not have permission to perform this action",
            )

        return membership

    return role_checker
