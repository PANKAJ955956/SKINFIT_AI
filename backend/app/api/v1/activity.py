from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import select
from app.models import ProductNote, Activity, WeeklyMenu, Routine
from app.auth.deps import get_current_user
from app.database.session import get_db
from app.ai.recommendation.engine import recommendation_engine
from app.ai.ingredients import matches

router = APIRouter(tags=["Personal care"])


class Note(BaseModel):
    saved: bool = False
    rating: int | None = Field(None, ge=1, le=5)
    review: str = Field("", max_length=1000)


class Entry(Note):
    product_id: str
    model_config = {"from_attributes": True}


@router.get("/me/products", response_model=list[Entry])
async def notes(user=Depends(get_current_user), db=Depends(get_db)):
    return (
        await db.scalars(select(ProductNote).where(ProductNote.user_id == user.id))
    ).all()


@router.put("/me/products/{product_id}", response_model=Entry)
async def update(
    product_id: str, payload: Note, user=Depends(get_current_user), db=Depends(get_db)
):
    if not any(p["id"] == product_id for p in recommendation_engine.products):
        raise HTTPException(404, "Unknown product")
    row = await db.merge(
        ProductNote(user_id=user.id, product_id=product_id, **payload.model_dump())
    )
    await db.commit()
    return row


@router.get("/me/events")
async def events(
    offset: int = Query(0, ge=0),
    limit: int = Query(25, ge=1, le=100),
    user=Depends(get_current_user),
    db=Depends(get_db),
):
    rows = await db.scalars(
        select(Activity)
        .where(Activity.user_id == user.id)
        .order_by(Activity.created_at.desc())
        .offset(offset)
        .limit(limit)
    )
    return [
        dict(action=r.action, at=r.created_at, duration_ms=r.duration_ms) for r in rows
    ]


@router.get("/wellness/history")
async def menus(user=Depends(get_current_user), db=Depends(get_db)):
    rows = await db.scalars(
        select(WeeklyMenu)
        .where(WeeklyMenu.user_id == user.id)
        .order_by(WeeklyMenu.created_at.desc())
        .limit(8)
    )
    return [dict(days=r.days, at=r.created_at) for r in rows]


class Plan(BaseModel):
    morning: list[str] = Field(max_length=8)
    evening: list[str] = Field(max_length=8)
    notes: str = Field("", max_length=500)
    model_config = {"from_attributes": True}


@router.get("/routine", response_model=Plan | None)
async def current(user=Depends(get_current_user), db=Depends(get_db)):
    return await db.scalar(
        select(Routine)
        .where(Routine.user_id == user.id)
        .order_by(Routine.created_at.desc())
        .limit(1)
    )


@router.post("/routine", response_model=Plan)
async def save(payload: Plan, user=Depends(get_current_user), db=Depends(get_db)):
    p = user.profile
    exclusions = (p.known_allergies or []) + (p.care_preferences or {}).get(
        "sensitivities", []
    )
    for key in payload.morning + payload.evening:
        item = next(
            (
                x
                for x in recommendation_engine.products
                if x["id"] == key and x["category"] == "skincare"
            ),
            None,
        )
        if (
            not item
            or not item["ingredients"]
            or any(matches(i, exclusions) for i in item["ingredients"])
        ):
            raise HTTPException(
                422,
                "Check this selection against your current allergy and sensitivity list.",
            )
    db.add(Routine(user_id=user.id, **payload.model_dump()))
    await db.commit()
    return payload
