"""Agent 5: Business Recommendation Agent."""
from __future__ import annotations

from typing import Any, Dict, List

from app.agents.base import BaseAgent


class BusinessRecommendationAgent(BaseAgent):
    agent_name = "business_recommendation_agent"
    role_description = "Synthesizes outputs from the other four agents into evidence-backed business recommendations."
    system_instruction = (
        "Act as the Business Recommendation Agent. Combine the outputs from market_research, "
        "competitor_analysis, pricing_intelligence, and product_gap agents into actionable, "
        "evidence-backed recommendations. Cite the supporting metrics and never invent facts. "
        "Return JSON with keys: summary (str), recommendations (list[dict]), "
        "priority_risks (list[str]), data_warnings (list[str])."
    )

    def has_sufficient_data(self, context: Dict[str, Any]) -> bool:
        upstream = context.get("upstream_agents", {})
        return any(
            isinstance(v, dict) and v.get("status") == "completed"
            for v in upstream.values()
        ) or context.get("pricing_summary", {}).get("total_products", 0) > 0

    def build_fallback_output(self, context: Dict[str, Any]) -> Dict[str, Any]:
        recommendations: List[Dict[str, str]] = []
        risks: List[str] = []

        gaps = context.get("product_gaps", [])
        high_gaps = [g for g in gaps if g.get("classification") in ("high_opportunity", "moderate_opportunity")]
        if high_gaps:
            lead = high_gaps[0]
            recommendations.append(
                {
                    "title": f"Evaluate adding '{lead['feature_name']}'",
                    "priority": "high" if lead["classification"] == "high_opportunity" else "medium",
                    "action": lead["evidence_summary"],
                    "evidence": (
                        f"Requests: {lead['customer_request_count']}, "
                        f"Competitor coverage: {lead['competitor_coverage_pct']:.1f}%, "
                        f"Evidence score: {lead['evidence_score']}/100."
                    ),
                }
            )

        below_market = [p for p in context.get("price_positioning", []) if p.get("position") == "below_market"]
        above_market = [p for p in context.get("price_positioning", []) if p.get("position") == "above_market"]
        if below_market:
            p = below_market[0]
            recommendations.append(
                {
                    "title": f"Review value/margin positioning for {p['name']}",
                    "priority": "medium",
                    "action": "Assess whether below-market pricing reflects intentional share capture or untapped margin headroom.",
                    "evidence": f"Priced ${p['price']:.2f} vs category avg ${p['category_average']:.2f} ({p['pct_from_avg']:.1f}%).",
                }
            )
        if above_market:
            p = above_market[0]
            risks.append(
                f"{p['name']} sits {p['pct_from_avg']:.1f}% above category average; vulnerable if feature differentiation erodes."
            )

        comps = context.get("competitor_comparison", [])
        if comps:
            recommendations.append(
                {
                    "title": f"Benchmark against {comps[0]['brand_name']}",
                    "priority": "medium",
                    "action": "Compare feature checklist and customer sentiment drivers against the top value-scoring peer.",
                    "evidence": f"Value score: {comps[0].get('value_score')}, avg price: {comps[0].get('average_price')}.",
                }
            )

        warnings = []
        if context.get("demo_product_count", 0) > 0:
            warnings.append(
                "Recommendations are grounded in demonstration records. Upload or integrate verified market data before commercial decisions."
            )

        return {
            "summary": (
                f"Synthesized {len(recommendations)} evidence-based recommendation(s) "
                "across market, competitor, pricing, and product gap analyses."
            ),
            "recommendations": recommendations,
            "priority_risks": risks or ["No acute pricing or competitive risk surfaced in current sample."],
            "data_warnings": warnings,
        }
