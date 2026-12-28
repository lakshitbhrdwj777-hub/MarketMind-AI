"""Shared orchestrator for all five MarketMind AI agents and AI Market Advisor chat."""
from __future__ import annotations

from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from app.agents.base import GeminiClient
from app.agents.business_recommendation import BusinessRecommendationAgent
from app.agents.competitor_analysis import CompetitorAnalysisAgent
from app.agents.market_research import MarketResearchAgent
from app.agents.pricing_intelligence import PricingIntelligenceAgent
from app.agents.product_gap import ProductGapAgent
from app.analytics.engine import (
    compute_category_distribution,
    compute_competitor_comparison,
    compute_feature_comparison_matrix,
    compute_historical_price_analysis,
    compute_price_positioning,
    compute_pricing_summary,
    compute_review_feedback_frequency,
    detect_product_gaps,
)
from app.models.entities import AIAgentOutput, AnalysisResult


class AgentOrchestrator:
    """Coordinates analytics context construction, agent execution, and persistence."""

    def __init__(self, client: Optional[GeminiClient] = None) -> None:
        self.client = client or GeminiClient()
        self.agents = {
            "market_research": MarketResearchAgent(self.client),
            "competitor_analysis": CompetitorAnalysisAgent(self.client),
            "pricing_intelligence": PricingIntelligenceAgent(self.client),
            "product_gap": ProductGapAgent(self.client),
            "business_recommendation": BusinessRecommendationAgent(self.client),
        }

    def build_context(
        self,
        products: List[Dict[str, Any]],
        price_observations: List[Dict[str, Any]],
        reviews: List[Dict[str, Any]],
        brand_ids: Optional[List[int]] = None,
    ) -> Dict[str, Any]:
        return {
            "pricing_summary": compute_pricing_summary(products),
            "price_positioning": compute_price_positioning(products),
            "category_distribution": compute_category_distribution(products),
            "historical_prices": compute_historical_price_analysis(price_observations),
            "competitor_comparison": compute_competitor_comparison(products, brand_ids=brand_ids),
            "feature_matrix": compute_feature_comparison_matrix(products),
            "review_feedback": compute_review_feedback_frequency(reviews),
            "product_gaps": detect_product_gaps(products, reviews),
            "demo_product_count": sum(1 for p in products if p.get("is_demo")),
            "total_reviews": len(reviews),
        }

    def run_single(
        self,
        agent_key: str,
        context: Dict[str, Any],
        db: Optional[Session] = None,
        category_id: Optional[int] = None,
        user_id: Optional[int] = None,
        analysis_result_id: Optional[int] = None,
    ) -> Dict[str, Any]:
        if agent_key not in self.agents:
            raise ValueError(f"Unknown agent '{agent_key}'. Valid: {', '.join(self.agents.keys())}")
        result = self.agents[agent_key].run(context)

        if db is not None:
            record = AIAgentOutput(
                agent_name=result["agent_name"],
                analysis_result_id=analysis_result_id,
                category_id=category_id,
                execution_mode=result["execution_mode"],
                status=result["status"],
                prompt_summary=result["prompt_summary"],
                input_metrics_json={"total_products": context.get("pricing_summary", {}).get("total_products", 0)},
                output_json=result["output_json"],
                confidence_note=result["confidence_note"],
                duration_ms=result["duration_ms"],
                error_message=result["error_message"],
                created_by_id=user_id,
            )
            db.add(record)
            db.commit()
            db.refresh(record)
            result["id"] = record.id
            result["created_at"] = record.created_at.isoformat()
        return result

    def run_full_pipeline(
        self,
        context: Dict[str, Any],
        db: Optional[Session] = None,
        category_id: Optional[int] = None,
        user_id: Optional[int] = None,
    ) -> Dict[str, Any]:
        analysis_id = None
        if db is not None:
            analysis = AnalysisResult(
                analysis_type="full_agent_pipeline",
                title="Full Five-Agent Market Intelligence Run",
                category_id=category_id,
                scope_json={"total_products": context.get("pricing_summary", {}).get("total_products", 0)},
                metrics_json={"pricing_summary": context.get("pricing_summary", {})},
                summary="Automated execution of all five specialized MarketMind AI agents.",
                created_by_id=user_id,
            )
            db.add(analysis)
            db.commit()
            db.refresh(analysis)
            analysis_id = analysis.id

        outputs: Dict[str, Any] = {}
        for key in ("market_research", "competitor_analysis", "pricing_intelligence", "product_gap"):
            outputs[key] = self.run_single(
                key, context, db=db, category_id=category_id, user_id=user_id, analysis_result_id=analysis_id
            )

        rec_context = {**context, "upstream_agents": outputs}
        outputs["business_recommendation"] = self.run_single(
            "business_recommendation",
            rec_context,
            db=db,
            category_id=category_id,
            user_id=user_id,
            analysis_result_id=analysis_id,
        )
        return {"analysis_result_id": analysis_id, "agents": outputs}

    def answer_advisor_question(
        self,
        question: str,
        context: Dict[str, Any],
    ) -> Dict[str, Any]:
        """Answer natural-language questions strictly using computed DB context."""
        total_products = context.get("pricing_summary", {}).get("total_products", 0)
        if total_products == 0:
            return {
                "answer": "I do not have any products in the database matching your filter yet, so I cannot provide an evidence-backed answer.",
                "execution_mode": "demo_mode" if not self.client.is_configured else "gemini_live",
                "supporting_metrics": {},
                "data_warnings": ["No product data available in the selected scope."],
            }

        if self.client.is_configured:
            try:
                resp = self.client.generate_json(
                    "Answer the user's market intelligence question using ONLY the supplied context JSON. "
                    "Clearly state when data is missing or demonstration-only. "
                    "Return JSON with keys: answer (str), supporting_points (list[str]), data_warnings (list[str]).",
                    {"question": question, "analytics_context": context},
                )
                return {
                    "answer": resp.get("answer", "No answer text returned."),
                    "execution_mode": "gemini_live",
                    "supporting_points": resp.get("supporting_points", []),
                    "supporting_metrics": context.get("pricing_summary", {}),
                    "data_warnings": resp.get("data_warnings", []),
                }
            except Exception as exc:
                return {
                    "answer": f"Live Gemini API call failed ({exc}). Here is the deterministic summary instead: "
                    + self._deterministic_advisor_answer(question, context)["answer"],
                    "execution_mode": "fallback_error",
                    "supporting_points": [],
                    "supporting_metrics": context.get("pricing_summary", {}),
                    "data_warnings": [f"Gemini error: {exc}"],
                }

        return self._deterministic_advisor_answer(question, context)

    @staticmethod
    def _deterministic_advisor_answer(question: str, context: Dict[str, Any]) -> Dict[str, Any]:
        q = question.lower()
        cats = context.get("category_distribution", [])
        comps = context.get("competitor_comparison", [])
        pos = context.get("price_positioning", [])
        gaps = context.get("product_gaps", [])
        feedback = context.get("review_feedback", {})
        demo_count = context.get("demo_product_count", 0)
        warnings = []
        if demo_count > 0:
            warnings.append("Answer derived from demonstration sample records (is_demo=True).")

        points: List[str] = []
        if any(w in q for w in ("value", "brand", "competitor")):
            if comps:
                top = comps[0]
                answer = (
                    f"Based on the current dataset, **{top['brand_name']}** has the highest computed value score "
                    f"({top.get('value_score')}/100) with average price ${top.get('average_price')} and average rating {top.get('average_rating')}."
                )
                points = [f"{c['brand_name']}: score {c.get('value_score')}, avg price ${c.get('average_price')}" for c in comps[:4]]
            else:
                answer = "Not enough brand comparison data is available."
        elif any(w in q for w in ("overpriced", "expensive", "price", "cheap")):
            above = [p for p in pos if p.get("position") == "above_market"]
            below = [p for p in pos if p.get("position") == "below_market"]
            if above:
                answer = f"Found {len(above)} product(s) priced above their category average: " + ", ".join(
                    f"{p['name']} (+{p['pct_from_avg']:.1f}%)" for p in above[:3]
                ) + "."
            else:
                answer = "No products are flagged as priced above category average in the current scope."
            points = [f"{p['name']}: ${p['price']} vs avg ${p['category_average']}" for p in (above + below)[:5]]
        elif any(w in q for w in ("request", "feature", "gap", "missing", "opportunit", "improve")):
            opps = [g for g in gaps if g.get("classification") in ("high_opportunity", "moderate_opportunity")]
            reqs = feedback.get("requested_features", [])
            if opps:
                answer = "Top evidence-backed feature gaps are: " + ", ".join(
                    f"{g['feature_name']} ({g['customer_request_count']} requests, {g['competitor_coverage_pct']}% coverage)"
                    for g in opps[:3]
                ) + "."
                points = [g["evidence_summary"] for g in opps[:4]]
            elif reqs:
                answer = "Customers most frequently requested: " + ", ".join(
                    f"{r['feature']} ({r['count']}x)" for r in reqs[:4]
                ) + ". However, coverage or sample size is insufficient to label them high-confidence gaps."
            else:
                answer = "No recurring feature requests are available in the current review dataset."
        elif "category" in q:
            if cats:
                top_cat = cats[0]
                answer = (
                    f"'{top_cat['category_name']}' currently has the largest coverage with "
                    f"{top_cat['product_count']} product(s) across {top_cat['brand_count']} brand(s)."
                )
                points = [f"{c['category_name']}: {c['product_count']} products, avg price ${c.get('average_price')}" for c in cats]
            else:
                answer = "No category metrics available."
        else:
            ps = context.get("pricing_summary", {})
            answer = (
                f"Currently tracking {ps.get('total_products', 0)} product(s) across {len(cats)} category(ies) "
                f"with an average price of ${ps.get('average_price')}, {len(comps)} brand(s), and "
                f"{sum(1 for g in gaps if g.get('classification') in ('high_opportunity', 'moderate_opportunity'))} evidence-backed product gap(s)."
            )
            points = [
                "Try asking about value for money, overpriced products, requested features, or product gaps.",
                "Set GEMINI_API_KEY in .env to enable live Gemini conversational responses.",
            ]

        return {
            "answer": answer,
            "execution_mode": "demo_mode",
            "supporting_points": points,
            "supporting_metrics": context.get("pricing_summary", {}),
            "data_warnings": warnings,
        }
