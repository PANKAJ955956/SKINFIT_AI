from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException

from app.auth.deps import get_current_user
from app.models.user import User
from app.schemas.wellness import (
    ExerciseResponse,
    FoodItemResponse,
)
from app.ai.recommendation.engine import recommendation_engine

router = APIRouter(prefix="/wellness", tags=["Wellness & Nutrition"])


from pydantic import BaseModel
from app.models import WeeklyMenu
from app.database.session import get_db


class Screen(BaseModel):
    screened: bool = False


class Menu(BaseModel):
    days: list[str]


@router.post("/plan", response_model=Menu)
async def generate_wellness_plan(
    payload: Screen, db=Depends(get_db), current_user: User = Depends(get_current_user)
):
    p = current_user.profile
    if (
        not payload.screened
        or not p
        or not p.age
        or p.age < 20
        or not p.height_cm
        or not p.weight_kg
        or p.weight_kg / (p.height_cm / 100) ** 2 < 18.5
        or p.known_allergies
    ):
        raise HTTPException(
            422,
            "Check profile and safety criteria. Ask a qualified dietitian for individual planning.",
        )
    prefs = {x.lower() for x in p.dietary_preferences}
    if prefs - {"vegetarian", "vegan", "gluten-free"}:
        raise HTTPException(422, "Unsupported dietary preference")
    grains = (
        ["rice", "millet"] if "gluten-free" in prefs else ["roti", "rice", "millet"]
    )
    proteins = ["dal", "chickpeas", "rajma"]
    if "vegan" not in prefs:
        proteins.extend(["paneer", "yogurt"])
    if not prefs.intersection({"vegan", "vegetarian"}):
        proteins.extend(["eggs", "chicken"])
    menu = Menu(
        days=[
            f"Fruit and poha · {grains[i % len(grains)]} with {proteins[i % len(proteins)]} and vegetables · vegetable khichdi with {proteins[(i + 1) % len(proteins)]}"
            for i in range(7)
        ]
    )

    db.add(WeeklyMenu(user_id=current_user.id, days=menu.days))
    await db.commit()
    return menu


@router.get("/exercises", response_model=List[ExerciseResponse])
async def list_exercises(category: Optional[str] = None):
    exercises = recommendation_engine.exercises
    if category:
        exercises = [
            e for e in exercises if e.get("category", "").lower() == category.lower()
        ]
    return exercises


@router.get("/foods", response_model=List[FoodItemResponse])
async def list_foods(category: Optional[str] = None):
    foods = recommendation_engine.foods
    if category:
        foods = [f for f in foods if f.get("category", "").lower() == category.lower()]
    return foods
