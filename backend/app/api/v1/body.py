from fastapi import Query
from starlette.concurrency import run_in_threadpool
from app.media import upload
from typing import Literal, List
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc

from app.auth.deps import get_current_user
from app.database.session import get_db
from app.models.user import User
from app.models.assessment import BodyAssessment
from app.schemas.body import (
    BMICalculateRequest,
    BMICalculateResponse,
    PoseAnalysisResponse,
    BodyAssessmentRequest,
    BodyAssessmentResponse,
)
from app.ai.body.analyzer import body_analyzer

router = APIRouter(prefix="/body", tags=["Body & Posture Analysis"])


@router.post("/bmi", response_model=BMICalculateResponse)
async def calculate_bmi_endpoint(payload: BMICalculateRequest):
    """Calculate BMI. Adult categories require age 20 or above."""
    try:
        res = body_analyzer.calculate_bmi(
            height_cm=payload.height_cm,
            weight_kg=payload.weight_kg,
            age=payload.age,
            gender=payload.gender,
        )
        return res
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.post("/pose", response_model=PoseAnalysisResponse)
async def analyze_pose_endpoint(
    view: Literal["front", "side"] = "front",
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    data = await upload(file, current_user, db)
    try:
        report = await run_in_threadpool(body_analyzer.analyze_pose, data, view)
    except ValueError:
        raise HTTPException(422, "Inconclusive. Show your full body in even light.")
    except Exception:
        raise HTTPException(503, "Pose model unavailable")
    p = current_user.profile
    if p and p.height_cm and p.weight_kg:
        bmi = body_analyzer.calculate_bmi(p.height_cm, p.weight_kg, p.age)
        db.add(
            BodyAssessment(
                user_id=current_user.id,
                height_cm=p.height_cm,
                weight_kg=p.weight_kg,
                bmi_value=bmi["bmi"],
                bmi_category=bmi["category"],
                shoulder_tilt_deg=report.get("shoulder_tilt_deg"),
                neck_inclination_deg=report.get("neck_inclination_deg"),
                torso_inclination_deg=report.get("torso_inclination_deg"),
                limitations=report["limitations"],
            )
        )
        await db.commit()
    return report


@router.post("/assessment", response_model=BodyAssessmentResponse)
async def create_body_assessment(
    payload: BodyAssessmentRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Creates a comprehensive body & posture assessment record."""
    bmi_data = body_analyzer.calculate_bmi(
        height_cm=payload.height_cm,
        weight_kg=payload.weight_kg,
        age=current_user.profile.age if current_user.profile else None,
    )

    assessment = BodyAssessment(
        user_id=current_user.id,
        height_cm=payload.height_cm,
        weight_kg=payload.weight_kg,
        bmi_value=bmi_data["bmi"],
        bmi_category=bmi_data["category"],
        limitations=[
            "BMI is a surrogate screening ratio and does not distinguish between adipose tissue and lean muscle mass.",
            "Visual posture estimations should be validated in an active clinic if persistent discomfort exists.",
        ],
    )
    db.add(assessment)
    await db.commit()
    await db.refresh(assessment)
    return assessment


@router.get("/history", response_model=List[BodyAssessmentResponse])
async def get_body_assessments_history(
    offset: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    query = (
        select(BodyAssessment)
        .where(BodyAssessment.user_id == current_user.id)
        .order_by(desc(BodyAssessment.created_at))
        .offset(offset)
        .limit(limit)
    )
    res = await db.execute(query)
    records = res.scalars().all()
    return records
