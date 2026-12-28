"""Agent 2: Competitor Analysis Agent."""
from __future__ import annotations

from typing import Any, Dict

from app.agents.base import BaseAgent


class CompetitorAnalysisAgent(BaseAgent):
    agent_name = "competitor_analysis_agent"
    role_description = "Compares competing brands, specifications, strengths, and weaknesses."
    system_instruction = (
        "Act as the Competitor Analysis Agent. Compare the brands in competitor_comparison "
        "and feature_coverage using ONLY provided values. Never invent specs or ratings. "
        "Return JSON with keys: summary (str), brand_assessments (list[dict]), "
        "competitive_landscape_notes (list[str]), data_warnings (list[str])."
    )

    def has_sufficient_data(self, context: Dict[str, Any]) -> bool:
        return len(context.get("competitor_comparison", [])) >= 1

    def build_fallback_output(self, context: Dict[str, Any]) -> Dict[str, Any]:
        comps = context.get("competitor_comparison", [])
        assessments = [
            {
                "brand_name": c["brand_name"],
                "product_count": c["product_count"],
                "average_price": c.get("average_price"),
                "average_rating": c.get("average_rating"),
                "value_score": c.get("value_score"),
                "strengths": c.get("strengths", []),
                "weaknesses": c.get("weaknesses", []),
            }
            for c in comps
        ]
        notes = []
        if len(comps) >= 2:
            leader = comps[0]
            notes.append(
                f"Highest computed value score belongs to {leader['brand_name']} "
                + (f"({leader['value_score']}/100)." if leader.get("value_score") is not None else "(insufficient rating/price data).")
            )
        else:
            notes.append("Only one brand is present in the current filter; add competitors for head-to-head comparison.")
        warnings = []
        if context.get("demo_product_count", 0) > 0:
            warnings.append("Comparison includes demonstration sample records.")

        return {
            "summary": f"Compared {len(comps)} brand(s) based on deterministic pricing, rating, and feature counts.",
            "brand_assessments": assessments,
            "competitive_landscape_notes": notes,
            "data_warnings": warnings,
        }
