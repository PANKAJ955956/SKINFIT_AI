from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select


from app.auth.deps import get_current_user, get_optional_current_user
from app.database.session import get_db
from app.models.user import User
from app.models.chat import ChatConversation, ChatMessage
from app.schemas.assistant import (
    ChatRequest,
    ChatResponse,
    ChatMessageSchema,
    RAGIngestResponse,
)
from app.rag.retriever import retriever
import asyncio, time
from app.models import Activity, WeeklyMenu
from app.agents import copilot
from app.api.v1.users import granted
from app.models import SkinAssessment, BodyAssessment, ProgressRecord
from app.ai.recommendation.engine import recommendation_engine

router = APIRouter(prefix="", tags=["Conversational Assistant & RAG"])


@router.post("/assistant/chat", response_model=ChatResponse)
async def chat_with_assistant(
    payload: ChatRequest,
    current_user: Optional[User] = Depends(get_optional_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Submits a user prompt to the RAG conversational assistant.
    Retrieves grounded evidence from clinical knowledge documents,
    calls the configured LLM provider, and appends citations.
    """
    started = time.monotonic()
    # Find or create conversation
    conv_id = payload.conversation_id
    previous = ""

    if current_user and conv_id:
        q = select(ChatConversation).where(
            ChatConversation.id == conv_id,
            ChatConversation.user_id == current_user.id,
        )
        res = await db.execute(q)
        conv = res.scalar_one_or_none()
        if not conv:
            raise HTTPException(404, "Conversation unavailable")
        previous = await db.scalar(
            select(ChatMessage.content)
            .where(ChatMessage.conversation_id == conv.id, ChatMessage.role == "user")
            .order_by(ChatMessage.created_at.desc())
            .limit(1)
        )

    elif current_user:
        conv = ChatConversation(user_id=current_user.id, title=payload.message[:50])
        db.add(conv)
        await db.flush()
        conv_id = conv.id
    else:
        conv_id = "guest-session"

    ctx = {}
    if current_user and await granted(db, current_user.id, "profile"):
        p = current_user.profile

        async def recent(cls):
            return (
                await db.scalars(
                    select(cls)
                    .where(cls.user_id == current_user.id)
                    .order_by(cls.created_at.desc())
                    .limit(2)
                )
            ).all()

        scans = await recent(SkinAssessment)
        poses = await recent(BodyAssessment)
        logs = await recent(ProgressRecord)
        if "posture" in payload.message.lower():
            if (
                poses
                and poses[0].neck_inclination_deg is not None
                and poses[0].posture_score is None
            ):
                ctx["skin"] = (
                    f"Side view · ear-to-shoulder angle {poses[0].neck_inclination_deg}° from vertical."
                )
            elif (
                poses
                and poses[0].shoulder_tilt_deg is not None
                and poses[0].posture_score is None
            ):
                ctx["skin"] = (
                    f"Shoulder tilt {poses[0].shoulder_tilt_deg}° in the image plane."
                )
        elif scans and scans[0].confidence_score is None:
            ctx["skin"] = scans[0].summary + " · " + " ".join(scans[0].limitations)
        if logs:
            ctx["progress"] = " · ".join(
                f"{r.record_date} — water {r.water_intake_liters} L, workout {r.workout_completed}"
                for r in logs
            )
        if p:
            ctx["allergies"] = p.known_allergies + (p.care_preferences or {}).get(
                "sensitivities", []
            )
            picks = recommendation_engine.recommend_skincare(
                p.self_reported_skin_type or "unknown",
                p.skin_concerns,
                p.known_allergies + (p.care_preferences or {}).get("sensitivities", []),
                p.budget_tier,
                p.dietary_preferences,
            )
            ctx["products"] = (
                "Demo catalogue · "
                + " ".join(r["product"]["name"] + " — " + r["rationale"] for r in picks)
                if picks
                else "No matching products."
            )
            menus = await recent(WeeklyMenu)
            ctx["wellness"] = (
                " · ".join(menus[0].days)
                if menus
                else (
                    "Use Wellness to build a weekly menu after reviewing the safety questions."
                )
            )
    try:
        result = await asyncio.wait_for(
            copilot.ainvoke(
                dict(
                    query=payload.message,
                    language=payload.language,
                    last=previous or "",
                    context=ctx,
                    external=payload.external_text,
                    evidence=payload.include_rag,
                )
            ),
            12,
        )
    except Exception:
        result = dict(
            answer="Assistant unavailable. Please retry.", route="unavailable"
        )
    assistant_content = result["answer"]
    citations = result.get("citations", [])

    # Persist messages if user is logged in
    if current_user and conv_id != "guest-session":
        user_msg = ChatMessage(
            conversation_id=conv_id, role="user", content=payload.message
        )
        bot_msg = ChatMessage(
            conversation_id=conv_id,
            role="assistant",
            content=assistant_content,
            citations=citations,
        )
        db.add(
            Activity(
                user_id=current_user.id,
                action="agent:" + result["route"],
                duration_ms=int((time.monotonic() - started) * 1000),
            )
        )
        db.add(user_msg)
        db.add(bot_msg)
        await db.commit()

    return ChatResponse(
        trace=["supervisor", result["route"], "gate"],
        conversation_id=conv_id,
        message=ChatMessageSchema(
            role="assistant", content=assistant_content, citations=citations
        ),
    )


@router.post("/rag/ingest", response_model=RAGIngestResponse)
def trigger_rag_ingest(user: User = Depends(get_current_user)):
    if not user.is_superuser:
        raise HTTPException(403, "Admin required")
    """Triggers indexing of reviewed knowledge documents."""
    result = retriever.ingest_documents()
    return RAGIngestResponse(
        status=result["status"],
        documents_ingested=result["documents_ingested"],
        chunks_created=result["chunks_created"],
        vector_store=result.get("vector_store", "memory"),
        message="Knowledge repository successfully synchronized and embedded.",
    )
