"""Five specialized AI agent endpoints & AI Market Advisor chat."""
from __future__ import annotations

from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.agents.orchestrator import AgentOrchestrator
from app.api.deps import get_current_user, load_analytics_dataset
from app.core.config import settings
from app.core.database import get_db
from app.models.entities import AIAgentOutput, User
from app.schemas import AdvisorChatRequest, AgentOutputOut, AgentRunRequest
from app.services.audit import log_activity

router = APIRouter(prefix="/agents", tags=["AI Agents"])

VALID_AGENTS = (
    "market_research",
    "competitor_analysis",
    "pricing_intelligence",
    "product_gap",
    "business_recommendation",
)


@router.get("/status")
def agent_system_status(_user: User = Depends(get_current_user)):
    orchestrator = AgentOrchestrator()
    return {
        "gemini_configured": settings.is_gemini_configured,
        "gemini_model": settings.gemini_model,
        "execution_mode": "gemini_live" if settings.is_gemini_configured else "demo_mode",
        "agents": [
            {"key": key, "name": agent.agent_name, "description": agent.role_description}
            for key, agent in orchestrator.agents.items()
        ],
    }


@router.post("/run/{agent_key}")
def run_agent(
    agent_key: str,
    payload: AgentRunRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    if agent_key not in VALID_AGENTS:
        raise HTTPException(
            status_code=404,
            detail=f"Unknown agent '{agent_key}'. Valid agents: {', '.join(VALID_AGENTS)}.",
        )
    products, observations, reviews = load_analytics_dataset(
        db, category_id=payload.category_id, brand_ids=payload.brand_ids
    )
    orchestrator = AgentOrchestrator()
    context = orchestrator.build_context(products, observations, reviews, brand_ids=payload.brand_ids)
    result = orchestrator.run_single(
        agent_key, context, db=db, category_id=payload.category_id, user_id=user.id
    )
    log_activity(db, "ai_agent_run", user.id, "agent", result.get("id"), {"agent_key": agent_key, "status": result["status"]})
    db.commit()
    return result


@router.post("/run-all")
def run_all_agents(
    payload: AgentRunRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    products, observations, reviews = load_analytics_dataset(
        db, category_id=payload.category_id, brand_ids=payload.brand_ids
    )
    orchestrator = AgentOrchestrator()
    context = orchestrator.build_context(products, observations, reviews, brand_ids=payload.brand_ids)
    pipeline = orchestrator.run_full_pipeline(
        context, db=db, category_id=payload.category_id, user_id=user.id
    )
    log_activity(db, "ai_pipeline_run", user.id, "analysis_result", pipeline.get("analysis_result_id"))
    db.commit()
    return pipeline


@router.post("/advisor/chat")
def advisor_chat(
    payload: AdvisorChatRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    products, observations, reviews = load_analytics_dataset(db, category_id=payload.category_id)
    orchestrator = AgentOrchestrator()
    context = orchestrator.build_context(products, observations, reviews)
    response = orchestrator.answer_advisor_question(payload.question, context)
    log_activity(db, "advisor_query", user.id, "advisor", None, {"question": payload.question[:120]})
    db.commit()
    return response


@router.get("/history", response_model=List[AgentOutputOut])
def get_agent_history(
    agent_name: Optional[str] = Query(None),
    limit: int = Query(30, ge=1, le=200),
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    query = db.query(AIAgentOutput)
    if agent_name:
        query = query.filter(AIAgentOutput.agent_name == agent_name)
    return query.order_by(AIAgentOutput.created_at.desc()).limit(limit).all()
