"""Agent 4: Product Gap Agent."""
from __future__ import annotations

from typing import Any, Dict

from app.agents.base import BaseAgent


class ProductGapAgent(BaseAgent):
    agent_name = "product_gap_agent"
    role_description = "Evaluates feature coverage and customer feedback to surface evidence-based product gaps."
    system_instruction = (
        "Act as the Product Gap Agent. Interpret the supplied evidence-scored product_gaps "
        "and review_feedback metrics. Do NOT treat single isolated complaints as validated opportunities. "
        "Return JSON with keys: summary (str), top_opportunities (list[dict]), "
        "monitor_only_signals (list[str]), data_warnings (list[str])."
    )

    def has_sufficient_data(self, context: Dict[str, Any]) -> bool:
        return bool(context.get("product_gaps"))

    def build_fallback_output(self, context: Dict[str, Any]) -> Dict[str, Any]:
        gaps = context.get("product_gaps", [])
        top = [g for g in gaps if g.get("classification") in ("high_opportunity", "moderate_opportunity")]
        sparse = [g for g in gaps if g.get("classification") in ("insufficient_evidence", "monitor_only")]

        top_out = [
            {
                "feature_name": g["feature_name"],
                "classification": g["classification"],
                "evidence_score": g["evidence_score"],
                "customer_request_count": g["customer_request_count"],
                "competitor_coverage_pct": g["competitor_coverage_pct"],
                "evidence_summary": g["evidence_summary"],
            }
            for g in top[:6]
        ]
        monitor_notes = [
            f"{g['feature_name']} ({g['classification']}): {g['customer_request_count']} request(s), "
            f"{g['competitor_coverage_pct']:.1f}% coverage."
            for g in sparse[:6]
        ]
        warnings = []
        if context.get("total_reviews", 0) < 5:
            warnings.append("Low review sample size; collect additional verified reviews to strengthen confidence.")
        if context.get("demo_product_count", 0) > 0:
            warnings.append("Gap findings are derived from demonstration review records.")

        return {
            "summary": (
                f"Identified {len(top)} evidence-backed product gap opportunity(ies) "
                f"and {len(sparse)} lower-confidence signal(s) from {context.get('total_reviews', 0)} review(s)."
            ),
            "top_opportunities": top_out,
            "monitor_only_signals": monitor_notes,
            "data_warnings": warnings,
        }
