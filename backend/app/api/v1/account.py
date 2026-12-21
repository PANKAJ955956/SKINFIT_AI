from starlette.concurrency import run_in_threadpool
from app.media import bucket, erase, settings
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.auth.deps import get_current_user
from app.database.session import get_db
from app.models.user import User
from app.models.assessment import ImageMetadata

router = APIRouter(prefix="/account", tags=["Account & Privacy"])


@router.delete("/images")
async def delete_all_user_images(
    current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)
):
    query = select(ImageMetadata).where(
        ImageMetadata.user_id == current_user.id, ImageMetadata.is_deleted == False
    )
    res = await db.execute(query)
    images = res.scalars().all()

    deleted_count = 0
    for img in images:
        await run_in_threadpool(erase, img)
        img.is_deleted = True
        deleted_count += 1
    await db.commit()
    return {
        "deleted_count": deleted_count,
        "message": f"Removed {deleted_count} saved photos.",
        "status": "success",
    }


@router.get("/images/{id}")
async def link(
    id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    img = await db.get(ImageMetadata, id)
    if (
        not img
        or img.is_deleted
        or img.user_id != current_user.id
        or not img.file_path.startswith("r2:" + current_user.id + "/")
    ):
        raise HTTPException(404, "Photo unavailable")
    return {
        "url": bucket().generate_presigned_url(
            "get_object",
            Params={"Bucket": settings.R2_BUCKET, "Key": img.file_path[3:]},
            ExpiresIn=60,
        )
    }


@router.delete("")
async def close(
    current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)
):
    await delete_all_user_images(current_user, db)
    from app.models import Activity, ProductNote, WeeklyMenu, Routine
    from sqlalchemy import delete

    for cls in (Activity, ProductNote, WeeklyMenu, Routine):
        await db.execute(delete(cls).where(cls.user_id == current_user.id))
    await db.delete(current_user)
    await db.commit()
    return {"status": "deleted"}
