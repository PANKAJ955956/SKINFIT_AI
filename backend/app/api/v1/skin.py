from fastapi import Query
from starlette.concurrency import run_in_threadpool
from app.media import upload, save, erase, granted
from typing import List
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc
from sqlalchemy.orm import selectinload

from app.auth.deps import get_current_user
from app.database.session import get_db
from app.models.user import User
from app.models.assessment import SkinAssessment, SkinFinding
from app.schemas.skin import (
    QualityCheckResponse,
    SkinAssessmentResponse,
    SkinAssessmentDetailResponse,
    SkinFindingResponse,
)
from app.ai.skin.analyzer import skin_analyzer

router = APIRouter(prefix="/skin", tags=["Facial Skin Analysis"])


@router.post("/quality-check", response_model=QualityCheckResponse)
async def check_image_quality(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    contents = await upload(file, current_user, db)
    try:
        return await run_in_threadpool(skin_analyzer.check_quality, contents)
    except Exception:
        raise HTTPException(422, "Image unreadable")


@router.post("/analyze", response_model=SkinAssessmentDetailResponse)
async def analyze_facial_skin(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    contents = await upload(file, current_user, db)
    try:
        analysis = await run_in_threadpool(
            skin_analyzer.analyze_skin, contents, current_user.id
        )
    except ValueError:
        raise HTTPException(
            422, "Inconclusive. Check lighting, focus and face position."
        )
    except Exception:
        raise HTTPException(503, "Face landmark model unavailable")
    image_meta = None
    if await granted(db, current_user.id, "retention"):
        image_meta = await run_in_threadpool(save, current_user.id, contents)
        db.add(image_meta)
    try:
        # Persist SkinAssessment
        assessment = SkinAssessment(
            user_id=current_user.id,
            image=image_meta,
            overall_clarity_score=analysis["overall_clarity_score"],
            estimated_skin_type=analysis["estimated_skin_type"],
            ita_angle=analysis["ita_angle"],
            skin_tone_label=analysis["skin_tone_label"],
            lighting_quality=analysis["lighting_quality"],
            sharpness_score=analysis["sharpness_score"],
            confidence_score=analysis["confidence_score"],
            acne_count=analysis["acne_count"],
            pigmentation_count=analysis["pigmentation_count"],
            wrinkle_score=analysis["wrinkle_score"],
            texture_score=analysis["texture_score"],
            summary=analysis["summary"],
            limitations=analysis["limitations"],
        )
        db.add(assessment)
        await db.flush()

        # Persist individual SkinFindings
        findings_response = []
        for f in analysis["findings"]:
            finding = SkinFinding(
                assessment_id=assessment.id,
                feature_type=f["feature_type"],
                anatomical_region=f["anatomical_region"],
                bounding_box=f["bounding_box"],
                severity=f["severity"],
                confidence=f["confidence"],
            )
            db.add(finding)
            findings_response.append(f)

        await db.commit()
    except Exception:
        if image_meta:
            await run_in_threadpool(erase, image_meta)
        raise
    await db.refresh(assessment)

    return {
        **assessment.__dict__,
        "findings": findings_response,
        "annotated_image_url": analysis["annotated_image_url"],
    }


@router.get("/assessments", response_model=List[SkinAssessmentResponse])
async def get_skin_assessments_history(
    offset: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    query = (
        select(SkinAssessment)
        .where(SkinAssessment.user_id == current_user.id)
        .order_by(desc(SkinAssessment.created_at))
        .offset(offset)
        .limit(limit)
    )
    res = await db.execute(query)
    records = res.scalars().all()
    return records


@router.get("/assessments/{id}", response_model=SkinAssessmentDetailResponse)
async def get_skin_assessment_detail(
    id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    query = (
        select(SkinAssessment)
        .where(SkinAssessment.id == id, SkinAssessment.user_id == current_user.id)
        .options(selectinload(SkinAssessment.findings))
    )
    res = await db.execute(query)
    assessment = res.scalar_one_or_none()

    if not assessment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Assessment record not found or unauthorized access",
        )

    findings = [
        SkinFindingResponse(
            id=f.id,
            feature_type=f.feature_type,
            anatomical_region=f.anatomical_region,
            bounding_box=f.bounding_box,
            severity=f.severity,
            confidence=f.confidence,
        )
        for f in assessment.findings
    ]

    return {**assessment.__dict__, "findings": findings, "annotated_image_url": None}
