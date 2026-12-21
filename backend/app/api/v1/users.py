from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.auth.deps import get_current_user
from app.database.session import get_db
from app.models.user import User, UserProfile, ConsentRecord
from app.schemas.user import (
    UserResponse,
    UserProfileUpdate,
    UserProfileResponse,
    ConsentRequest,
    ConsentResponse,
)

router = APIRouter(prefix="/users", tags=["Users & Profiles"])


@router.get("/me", response_model=UserResponse)
async def get_current_user_profile(
    current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)
):
    query = (
        select(User)
        .where(User.id == current_user.id)
        .options(selectinload(User.profile))
    )
    res = await db.execute(query)
    user = res.scalar_one()
    return user


@router.put("/profile", response_model=UserProfileResponse)
async def update_profile(
    payload: UserProfileUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    query = select(UserProfile).where(UserProfile.user_id == current_user.id)
    res = await db.execute(query)
    profile = res.scalar_one_or_none()

    if not profile:
        profile = UserProfile(user_id=current_user.id)
        db.add(profile)

    # Update profile fields
    update_data = payload.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(profile, key, value)

    profile.updated_at = datetime.now(timezone.utc)
    await db.commit()
    await db.refresh(profile)
    return profile


@router.post("/consent", response_model=ConsentResponse)
async def manage_consent(
    payload: ConsentRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    if payload.consent_type not in {"processing:v2", "retention:v2", "profile:v2"}:
        raise HTTPException(422, "Unsupported consent")
    row = ConsentRecord(
        user_id=current_user.id,
        **payload.model_dump(),
        revoked_at=None if payload.is_granted else datetime.now(timezone.utc),
    )
    from app.models import Activity

    db.add(
        Activity(
            user_id=current_user.id,
            action=payload.consent_type
            + (":granted" if payload.is_granted else ":revoked"),
        )
    )
    db.add(row)
    await db.commit()
    return row


async def granted(db, uid, kind):
    return bool(
        await db.scalar(
            select(ConsentRecord.is_granted)
            .where(
                ConsentRecord.user_id == uid, ConsentRecord.consent_type == kind + ":v2"
            )
            .order_by(ConsentRecord.granted_at.desc(), ConsentRecord.id.desc())
            .limit(1)
        )
    )


@router.get("/consent")
async def preferences(
    current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)
):
    return {
        k: await granted(db, current_user.id, k)
        for k in ("processing", "retention", "profile")
    }
